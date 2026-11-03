"""Private local conversations and durable, idempotent assistant runs.

The model still has only Assistant's existing tools. Reconnect observes a run;
it never repeats a tool or submits a previous user turn again.
"""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
import re
import threading
import time

from .engine import now
from .files import ManagerError
from .permissions import ChatActions

ACTIVE = ('queued', 'running', 'stopping')


class Conversations:
    def __init__(self, engine, assistant):
        self.engine, self.assistant, self.store = engine, assistant, engine.store
        self.actions = ChatActions(engine)

    @staticmethod
    def read(db, kind, identifier, default=None):
        row = db.execute('SELECT value FROM records WHERE kind=? AND id=?', (kind, identifier)).fetchone()
        return json.loads(row[0]) if row else default

    @staticmethod
    def write(db, kind, identifier, value):
        db.execute('INSERT INTO records VALUES (?,?,?) ON CONFLICT(kind,id) DO UPDATE SET value=excluded.value', (kind, identifier, json.dumps(value)))

    def thread(self, profile):
        self.validate_identifier(profile)
        selected = self.engine.profile_record(profile)
        thread = self.store.get('conversation', profile, {'messages': []})
        run = self.get(thread['run']) if thread.get('run') else None
        thread = self.store.get('conversation', profile, {'messages': []})
        messages = thread.get('messages', [])
        visible = []
        for message in messages[-200:]:
            message = dict(message)
            if message.get('role') == 'assistant':
                try:
                    references = message.get('modReferences')
                    if references is None: references = self.engine.catalog.references(message.get('text', ''), game=selected.get('version'))
                    message['mods'] = self.engine.catalog.reference_cards(references, selected.get('version'))
                except (ManagerError, OSError):message['mods'] = []
            visible.append(message)
        return {'profile': profile, 'messages': visible, 'olderCount': max(0, len(messages)-200), 'run': run, 'permission': self.actions.policy(profile), 'actions': self.actions.list(profile)}

    def start(self, profile, text, request_id):
        self.validate_identifier(profile)
        selected = self.engine.profile_record(profile)
        permission = self.actions.policy(profile)
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= 4000:
            raise ManagerError('Enter a message of 1–4000 characters.')
        if not isinstance(request_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{16,80}', request_id):
            raise ManagerError('Invalid assistant request identifier.')
        text = text.strip()
        digest = hashlib.sha256(json.dumps([profile, text]).encode()).hexdigest()
        # Reconcile any dead worker before checking the active-profile slot.
        self.thread(profile)
        created = False
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            run = self.read(db, 'assistant-run', request_id)
            if run:
                if run.get('digest') != digest:
                    raise ManagerError('That request identifier belongs to a different assistant request.')
            else:
                if not self.assistant.status()['configured']:
                    raise ManagerError('Connect an AI provider in Settings → AI connection.')
                thread = self.read(db, 'conversation', profile, {'messages': []})
                previous = self.read(db, 'assistant-run', thread.get('run'))
                if previous and previous['status'] in ACTIVE:
                    raise ManagerError('This profile already has an assistant request running.')
                run = {'id': request_id, 'profile': profile, 'profileRevision': self.revision(selected), 'permission': permission, 'requests': [], 'digest': digest, 'status': 'queued', 'created': now(), 'updated': now(), 'workerPid': os.getpid(), 'activity': 'Waiting for assistant…', 'events': [], 'effects': [], 'text': ''}
                thread['messages'].append({'id': request_id+'.user', 'role': 'user', 'text': text, 'created': now()})
                thread['run'] = request_id
                self.write(db, 'conversation', profile, thread)
                self.write(db, 'assistant-run', request_id, run)
                created = True
        if created:
            threading.Thread(target=self.work, args=(request_id,), daemon=True, name='vector-assistant').start()
        return self.public(run)

    def propose(self, identifier, arguments):
        run = self.store.get('assistant-run', identifier)
        if not run or self.cancelled(identifier): raise ManagerError('The request was stopped.')
        request = {'id': arguments['id'], 'type': arguments['action']}
        if arguments['action'] == 'install' and arguments['version'] is not None: request['version'] = arguments['version']
        requests = list(run.get('requests', []))
        if any(item['type'] != request['type'] for item in requests): raise ManagerError('Request installs and removals in separate messages.')
        if not any(item['id'] == request['id'] for item in requests): requests.append(request)
        normalized = self.engine.validate_requests(run['profile'], requests)
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            current = self.read(db, 'assistant-run', identifier)
            if current['status'] not in ('queued', 'running'): raise ManagerError('The request was stopped.')
            current['requests'] = normalized
            self.write(db, 'assistant-run', identifier, current)
        return {'proposed': normalized, 'gameFilesChanged': False, 'permissionsHandledByVector': True}

    @staticmethod
    def validate_identifier(identifier):
        if not isinstance(identifier, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', identifier):
            raise ManagerError('Invalid profile or assistant run identifier.')

    @staticmethod
    def revision(profile):
        return {key: profile.get(key) for key in ('path', 'version', 'managed', 'draft')}

    @staticmethod
    def public(run):
        return {key: value for key, value in run.items() if key not in ('digest', 'workerPid', 'profileRevision')}

    def get(self, identifier):
        self.validate_identifier(identifier)
        run = self.store.get('assistant-run', identifier)
        if not run: raise ManagerError('That assistant run was not found.')
        self.engine.profile_record(run['profile'])
        if run['status'] in ACTIVE:
            alive = False
            try:
                pid = run.get('workerPid', -1)
                if isinstance(pid, int) and pid > 0:
                    os.kill(pid, 0); alive = True
            except OSError: pass
            updated = run.get('updated', run.get('created'))
            try: expired = updated and (datetime.now(timezone.utc)-datetime.fromisoformat(updated)).total_seconds() > 300
            except (ValueError, TypeError): expired = True
            if not alive or expired:
                self.finish(identifier, 'interrupted', 'The assistant was interrupted. Completed actions are retained; review the current queue before sending another request.')
                run = self.store.get('assistant-run', identifier)
        return self.public(run)

    def cancel(self, identifier):
        self.get(identifier)
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            run = self.read(db, 'assistant-run', identifier)
            if run['status'] in ACTIVE:
                run.update(status='stopping', activity='Stopping… Waiting for the active request to return.', updated=now())
                self.write(db, 'assistant-run', identifier, run)
        action = self.store.get('chat-action', identifier)
        if action and action['status'] in ('resolving', 'starting', 'applying', 'cancelling'):
            self.actions.decide(action['profile'], identifier, 'cancel')
        return self.public(run)

    def cancelled(self, identifier):
        run = self.store.get('assistant-run', identifier)
        return not run or run['status'] == 'stopping' or run['status'] not in ACTIVE

    def progress(self, identifier, event, effects):
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            run = self.read(db, 'assistant-run', identifier)
            if run['status'] not in ACTIVE:return
            run['effects'] = list(effects)
            if event.get('phase')=='tool_complete':run['completedSteps']=event.get('step',run.get('completedSteps',0)+1)
            run['events'] = [*run['events'], {**event, 'at': now()}][-80:]
            if run['status'] != 'stopping':run['activity'] = event['label']
            run['updated'] = now()
            self.write(db, 'assistant-run', identifier, run)

    def finish(self, identifier, status, text, effects=None, references=None, stop_reason=None):
        with self.store.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            run = self.read(db, 'assistant-run', identifier)
            if not run or run['status'] not in ACTIVE:return
            # A Stop racing the final response wins; completed effects still matter.
            if run['status'] == 'stopping' and status != 'interrupted':
                status, text = 'cancelled', 'Stopped. Review any completed actions and queued requests before continuing.'
            run.update(status=status, text=text, activity='', updated=now(), ended=now(), stopReason='cancelled' if status=='cancelled' else stop_reason or status)
            if effects is not None:run['effects'] = list(effects)
            thread = self.read(db, 'conversation', run['profile'], {'messages': []})
            message = {'id': identifier+'.assistant', 'role': 'assistant', 'text': text, 'status': status, 'created': now()}
            if references is not None and status in ('succeeded','partial'):message['modReferences'] = references
            thread['messages'].append(message)
            self.write(db, 'conversation', run['profile'], thread)
            self.write(db, 'assistant-run', identifier, run)

    def work(self, identifier):
        try:
            # A distinct lock serializes provider/tool loops across both local servers.
            with (self.engine.home/'assistant-run.lock').open('a+') as file:
                deadline = time.monotonic()+120
                while True:
                    if self.cancelled(identifier):
                        self.finish(identifier, 'cancelled', 'Stopped before starting.');return
                    try:
                        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB);break
                    except BlockingIOError:
                        if time.monotonic() >= deadline:raise ManagerError('The assistant is busy. Try again after the current request finishes.')
                        time.sleep(.1)
                try:
                    run = self.store.get('assistant-run', identifier)
                    selected = self.engine.profile_record(run['profile'])
                    if self.revision(selected) != run.get('profileRevision'):
                        raise ManagerError('The profile configuration changed before this request started. Send a fresh request.')
                    with self.store.connection() as db:
                        db.execute('BEGIN IMMEDIATE')
                        current = self.read(db, 'assistant-run', identifier)
                        if current['status'] == 'queued':
                            current.update(status='running', updated=now())
                            self.write(db, 'assistant-run', identifier, current)
                    thread = self.store.get('conversation', run['profile'])
                    history = [{'role': m['role'], 'text': m['text'][:4000]} for m in thread['messages'][-16:]]
                    result = self.assistant.run(run['profile'], history, progress=lambda event,effects:self.progress(identifier,event,effects), cancelled=lambda:self.cancelled(identifier), request_change=lambda arguments:self.propose(identifier,arguments), permission=run.get('permission', {'mode':'ask','revision':0}))
                    current = self.store.get('assistant-run', identifier)
                    if current.get('requests') and not result.get('cancelled') and not self.cancelled(identifier):
                        captured = dict(current.get('permission', {'mode':'ask','revision':0}))
                        if result.get('partial'): captured['mode'] = 'ask'
                        action = self.actions.begin(run['profile'], current['requests'], identifier, captured)
                        result['effects'].append({'type':'action', 'id':action['id']})
                    status = 'cancelled' if result.get('cancelled') else 'partial' if result.get('partial') else 'succeeded'
                    self.finish(identifier, status, result['text'], result['effects'], result.get('modReferences'), result.get('stopReason'))
                finally:fcntl.flock(file, fcntl.LOCK_UN)
        except ManagerError as error:
            run = self.store.get('assistant-run', identifier)
            self.finish(identifier, 'partial' if run and run.get('effects') else 'failed', str(error))
        except Exception:
            self.finish(identifier, 'failed', 'The assistant run stopped unexpectedly. Review the current queue before trying again.')
