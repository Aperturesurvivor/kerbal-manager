"""Host-owned profile permissions and durable CKAN actions for Chat.

The model proposes typed mod requests. Only this coordinator authorizes an
explicit resolved plan; it never grants arbitrary tools or filesystem access.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
import re
import threading
import time

from .engine import now
from .files import ManagerError

MODES = {'ask': 0, 'auto': 1, 'full': 2}
ACTIVE = ('resolving', 'starting', 'applying', 'cancelling')


class ChatActions:
    def __init__(self, engine):
        self.engine, self.store = engine, engine.store
        self.workers = set()

    def spawn(self, target, identifier):
        def work():
            try: target(identifier)
            finally: self.workers.discard(threading.current_thread())
        worker = threading.Thread(target=work, daemon=True, name='vector-chat-action')
        self.workers.add(worker); worker.start()

    @staticmethod
    def identifier(value):
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value):
            raise ManagerError('Invalid chat action or profile identifier.')

    @staticmethod
    def read(db, kind, identifier):
        row = db.execute('SELECT value FROM records WHERE kind=? AND id=?', (kind, identifier)).fetchone()
        return json.loads(row[0]) if row else None

    @staticmethod
    def write(db, kind, identifier, value):
        db.execute('INSERT INTO records VALUES (?,?,?) ON CONFLICT(kind,id) DO UPDATE SET value=excluded.value', (kind, identifier, json.dumps(value)))

    def policy(self, profile):
        self.identifier(profile); self.engine.profile_record(profile)
        return self.store.get('chat-permission', profile, {'mode': 'ask', 'revision': 0})

    def set_policy(self, profile, mode):
        self.policy(profile)
        if not isinstance(mode, str) or mode not in MODES: raise ManagerError('Choose a supported chat permission mode.')
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            previous = self.read(db, 'chat-permission', profile) or {'mode': 'ask', 'revision': 0}
            if previous['mode'] == mode: return previous
            current = {'mode': mode, 'revision': previous['revision'] + 1}
            self.write(db, 'chat-permission', profile, current)
        return current

    @staticmethod
    def revision(profile):
        return {key: profile.get(key) for key in ('path', 'version', 'managed', 'draft')}

    def public(self, action):
        keys = ('id', 'run', 'profile', 'status', 'changes', 'downloadBytes', 'created', 'updated', 'job', 'verified', 'message', 'automatic', 'origin', 'requests')
        result = {key: action[key] for key in keys if key in action}
        # Observe the durable job; polling never resubmits or mutates an install.
        job = self.store.get('job', action.get('job')) if action.get('job') else None
        if job and job.get('chatAction') == action['id'] and job.get('profile') == action['profile']:
            result['progress'] = job.get('progress')
        return result

    def begin_manual(self, profile, mod_id, action, version, request_id):
        if action not in ('install', 'remove'): raise ManagerError('Choose install or remove.')
        request = {'id': mod_id, 'type': action}
        if action == 'install' and version is not None: request['version'] = version
        return self.begin(profile, [request], request_id, self.policy(profile), origin='manual')

    def begin_external(self,profile,requests,request_id):
        policy=self.policy(profile)
        return self.begin(profile,requests,request_id,{'mode':'ask','revision':policy['revision']},origin='mcp')

    def begin(self, profile, requests, run, policy, origin='chat'):
        self.identifier(run); self.identifier(profile)
        selected = self.engine.profile_record(profile)
        digest = hashlib.sha256(json.dumps([profile, requests, origin], sort_keys=True).encode()).hexdigest()
        previous = self.store.get('chat-action', run)
        if previous:
            if previous.get('digest') != digest: raise ManagerError('That chat action identifier belongs to a different request.')
            return self.get(run)
        normalized = self.engine.validate_requests(profile, requests)
        if not normalized: raise ManagerError('Choose at least one mod change.')
        if not isinstance(policy, dict) or policy.get('mode') not in MODES: raise ManagerError('Invalid captured permission mode.')
        action = {'id': run, 'run': run, 'profile': profile, 'origin': origin, 'profileRevision': self.revision(selected), 'digest': digest, 'requests': normalized, 'policy': policy, 'status': 'resolving', 'phase': 'plan', 'workerPid': os.getpid(), 'created': now(), 'updated': now(), 'heartbeat': now(), 'changes': [], 'job': None, 'message': 'Checking dependencies with CKAN…', 'automatic': False}
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            existing = self.read(db, 'chat-action', run)
            if existing:
                if existing['digest'] != digest: raise ManagerError('That action identifier is already in use.')
                return self.public(existing)
            self.write(db, 'chat-action', run, action)
        self.spawn(self.prepare, run)
        return self.public(action)

    def update(self, identifier, **values):
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            action = self.read(db, 'chat-action', identifier)
            action.update(values, updated=now())
            if values.get('status') in ACTIVE: action['heartbeat'] = now()
            self.write(db, 'chat-action', identifier, action)
        return action

    def touch(self, identifier):
        # Worker liveness is private; polling should not redraw an unchanged card.
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            action = self.read(db, 'chat-action', identifier)
            if action and action['status'] in ACTIVE:
                action['heartbeat'] = now()
                self.write(db, 'chat-action', identifier, action)

    def get(self, identifier):
        self.identifier(identifier)
        action = self.store.get('chat-action', identifier)
        if not action: raise ManagerError('That chat action was not found.')
        self.engine.profile_record(action['profile'])
        if action['status'] in ACTIVE:
            # The tagged job is durable even if the submitting worker died before
            # linking its ID. Observing it is safe; submitting it again is not.
            label = 'Apply reviewed changes' if action.get('phase') == 'apply' else 'Resolve change plan'
            jobs = [job for job in self.store.all('job') if job.get('chatAction') == identifier and job['label'] == label]
            job = jobs[-1] if jobs else None
            if job and action.get('job') != job['id']: action = self.update(identifier, job=job['id'])
            if job and action.get('phase') == 'apply' and job['status'] not in ('queued', 'running'):
                action = self.finish_job(identifier, job)
            else:
                try:
                    pid = action.get('workerPid', -1)
                    if pid < 1: raise ProcessLookupError()
                    os.kill(pid, 0)
                    alive = True
                except OSError: alive = False
                quiet = (datetime.now(timezone.utc)-datetime.fromisoformat(action.get('heartbeat', action['updated']))).total_seconds()
                if not alive or (quiet > 60 and (not job or job['status'] not in ('queued', 'running'))):
                    action = self.update(identifier, status='interrupted', message='Interrupted. No action will be replayed; send a fresh request.')
        return self.public(action)

    def list(self, profile):
        self.policy(profile)
        records = [a for a in self.store.all('chat-action') if a['profile'] == profile]
        recent = {a['id'] for a in records[-20:]}
        return [self.get(a['id']) for a in records if a['id'] in recent or a['status'] in (*ACTIVE, 'awaiting_approval')]

    def cancelled(self, identifier):
        action = self.store.get('chat-action', identifier)
        run = self.store.get('assistant-run', action['run']) if action else None
        return not action or action.get('cancelRequested', False) or action['status'] == 'cancelling' or (run and run['status'] in ('stopping', 'cancelled', 'interrupted'))

    def wait_job(self, identifier, job):
        touched = 0
        while True:
            if time.monotonic() - touched >= 1:
                self.touch(identifier); touched = time.monotonic()
            current = self.engine.get_job(job['id'])
            if current['status'] not in ('queued', 'running'): return current
            if self.cancelled(identifier): self.engine.cancel(job['id'])
            time.sleep(.08)

    def eligible(self, action, plan):
        if action.get('origin')=='mcp':return False
        if action.get('origin') == 'manual':
            installed = self.engine.installed_metadata(self.engine.profile(action['profile']))
            return bool(plan['changes']) and all(c['type'] == 'install' and c['id'] not in installed for c in plan['changes'])
        current = self.policy(action['profile'])
        if current['revision'] != action['policy']['revision']: return False
        rank = min(MODES[action['policy']['mode']], MODES[current['mode']])
        if rank == MODES['full']: return True
        if rank != MODES['auto']: return False
        installed = self.engine.installed_metadata(self.engine.profile(action['profile']))
        return bool(plan['changes']) and all(c['type'] == 'install' and c['id'] not in installed for c in plan['changes'])

    def prepare(self, identifier):
        try:
            action = self.store.get('chat-action', identifier)
            if self.cancelled(identifier):
                self.update(identifier, status='cancelled', message='Stopped before changes.'); return
            job = self.engine.plan(action['profile'], requests=action['requests'], context={'chatAction': identifier})
            self.update(identifier, job=job['id'])
            job = self.wait_job(identifier, job)
            if job['status'] != 'succeeded':
                self.update(identifier, status='cancelled' if self.cancelled(identifier) else 'failed', message='The request could not be validated. No mod changes were applied.'); return
            if self.cancelled(identifier):
                self.update(identifier, status='cancelled', message='Stopped before changes.'); return
            plan = job['result']; requested = {r['id'] for r in action['requests']}
            changes = [{key: change.get(key) for key in ('id', 'name', 'version', 'type', 'size')} | {'requested': change['id'] in requested} for change in plan['changes']]
            automatic = self.eligible(action, plan)
            with self.store.connection() as db:
                db.execute('BEGIN IMMEDIATE')
                current = self.read(db, 'chat-action', identifier)
                if current['status'] != 'resolving':
                    if current.get('cancelRequested'):
                        current.update(status='cancelled', message='Stopped before changes.', updated=now()); self.write(db, 'chat-action', identifier, current)
                    return
                current.update(plan=plan['id'], changes=changes, downloadBytes=plan['downloadBytes'], status='starting' if automatic else 'awaiting_approval', phase='apply' if automatic else 'approval', job=None, automatic=automatic, authority='policy' if automatic else None, message='Applying validated changes…' if automatic else 'Allow these changes to this profile?', updated=now(), heartbeat=now())
                self.write(db, 'chat-action', identifier, current)
            if automatic: self.apply(identifier)
        except Exception:
            self.fail(identifier, 'The request could not be prepared. Open Configuration → Recent operations for details.')

    def authorize(self, identifier):
        action = self.store.get('chat-action', identifier)
        if not action or action['status'] not in ('starting', 'applying') or self.cancelled(identifier):
            raise ManagerError('This chat action has been stopped or is no longer authorized.')
        if self.revision(self.engine.profile_record(action['profile'])) != action['profileRevision']:
            raise ManagerError('The profile configuration changed. Send a fresh request.')
        plan = self.engine.review_plan(action['plan'])
        if action.get('authority') == 'policy' and not self.eligible(action, plan):
            raise ManagerError('Automatic permission changed. Review a fresh request.')
        if action.get('authority') not in ('once', 'policy'): raise ManagerError('This action needs approval.')
        return True

    def decide(self, profile, identifier, decision):
        self.identifier(profile); self.get(identifier)
        if decision not in ('allow', 'decline', 'cancel'): raise ManagerError('Choose Allow once or Decline.')
        start = False
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            action = self.read(db, 'chat-action', identifier)
            if action['profile'] != profile: raise ManagerError('That permission request belongs to another profile.')
            if decision == 'cancel' and action['status'] in ACTIVE:
                action.update(status='cancelling', cancelRequested=True, message='Stopping safely…', updated=now())
            elif action['status'] == 'awaiting_approval':
                if decision == 'allow':
                    action.update(status='starting', phase='apply', workerPid=os.getpid(), job=None, authority='once', automatic=False, message='Applying approved changes…', updated=now(), heartbeat=now()); start = True
                else: action.update(status='declined', message='Declined. No mod changes were applied.', updated=now())
            elif decision == 'allow' and action['status'] in ('starting', 'applying', 'completed'): pass
            elif decision == 'decline' and action['status'] == 'declined': pass
            elif decision == 'cancel' and action['status'] in ('cancelled', 'completed', 'failed', 'interrupted'): pass
            else: raise ManagerError('That request is no longer waiting for this decision.')
            self.write(db, 'chat-action', identifier, action)
        if decision == 'cancel' and action.get('job'): self.engine.cancel(action['job'])
        if start: self.spawn(self.apply, identifier)
        return self.public(action)

    def finish_job(self, identifier, job):
        success = job['status'] == 'succeeded'
        return self.update(identifier, status='completed' if success else 'cancelled' if job['status'] == 'cancelled' else 'interrupted' if job['status'] == 'interrupted' else 'failed', verified=bool(success and job.get('result', {}).get('verified')), message='Changes applied and verified.' if success else 'Stopped or failed. Review the saved recovery point and operation result in Configuration.')

    def fail(self, identifier, message):
        current = self.store.get('chat-action', identifier)
        if current and current['status'] in ACTIVE:
            self.update(identifier, status='cancelled' if self.cancelled(identifier) else 'failed', message=message)

    def apply(self, identifier):
        try:
            action = self.store.get('chat-action', identifier)
            self.authorize(identifier)
            job = self.engine.apply(action['plan'], context={'chatAction': identifier}, authorize=lambda: self.authorize(identifier))
            self.update(identifier, status='applying', job=job['id'])
            self.finish_job(identifier, self.wait_job(identifier, job))
        except Exception:
            self.fail(identifier, 'Changes were not completed. Review the operation and recovery point in Configuration before trying again.')
