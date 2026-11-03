"""Provider wire adapters. All tool execution remains in Vector's host harness."""
import ipaddress
import json
from urllib.parse import urlsplit, urlunsplit

from .files import ManagerError

# name, fixed endpoint, protocol, environment prefix, suggested model
PROVIDERS = {
    'grok-subscription': ('Grok subscription', '', 'subscription', 'GROK_SUBSCRIPTION', 'grok-4.6'),
    'openai': ('OpenAI', 'https://api.openai.com/v1/responses', 'responses', 'OPENAI', 'gpt-6-luna'),
    'openrouter': ('OpenRouter', 'https://openrouter.ai/api/v1/responses', 'responses', 'OPENROUTER', 'openai/gpt-6-luna'),
    'anthropic': ('Anthropic / Claude', 'https://api.anthropic.com/v1/messages', 'anthropic', 'ANTHROPIC', ''),
    'google': ('Google Gemini', 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions', 'chat', 'GEMINI', 'gemini-3.8-flash'),
    'xai': ('xAI / Grok', 'https://api.x.ai/v1/chat/completions', 'chat', 'XAI', 'grok-4.7'),
    'deepseek': ('DeepSeek', 'https://api.deepseek.com/chat/completions', 'chat', 'DEEPSEEK', 'deepseek-flash'),
    'mistral': ('Mistral', 'https://api.mistral.ai/v1/chat/completions', 'chat', 'MISTRAL', ''),
    'groq': ('Groq', 'https://api.groq.com/openai/v1/chat/completions', 'chat', 'GROQ', ''),
    'together': ('Together AI', 'https://api.together.ai/v1/chat/completions', 'chat', 'TOGETHER', ''),
    'fireworks': ('Fireworks AI', 'https://api.fireworks.ai/inference/v1/chat/completions', 'chat', 'FIREWORKS', ''),
    'cerebras': ('Cerebras', 'https://api.cerebras.ai/v1/chat/completions', 'chat', 'CEREBRAS', ''),
    'custom': ('OpenAI-compatible / local', '', 'chat', 'CUSTOM', ''),
}


def custom_endpoint(value):
    if not isinstance(value, str) or not 1 <= len(value) <= 500 or any(c.isspace() for c in value):
        raise ManagerError('Enter the provider’s API base URL.')
    try:
        parsed = urlsplit(value)
        host, port = parsed.hostname, parsed.port
        local = host == 'localhost'
        try: local = local or ipaddress.ip_address(host).is_loopback
        except ValueError: pass
        if not host or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.scheme not in ('http', 'https') or (parsed.scheme == 'http' and not local):
            raise ValueError()
    except (ValueError, TypeError):
        raise ManagerError('Use an HTTPS base URL without credentials, query or fragment. HTTP is allowed only for localhost.') from None
    base = urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip('/'), '', ''))
    if base.endswith('/chat/completions'): base = base[:-len('/chat/completions')]
    return base + '/chat/completions', local


def messages(history, protocol):
    result = []
    for item in history:
        if item.get('role') in ('user', 'assistant'):
            content = item['content']
            result.append({'role': item['role'], 'content': [{'type':'text','text':content}] if protocol == 'anthropic' else content})
        elif item.get('type') == 'provider_message':
            result.append(item['message'])
        elif item.get('type') == 'function_call_output':
            if protocol == 'anthropic':
                content = {'type':'tool_result', 'tool_use_id':item['call_id'], 'content':item['output']}
                if result and result[-1]['role'] == 'user': result[-1]['content'].append(content)
                else: result.append({'role':'user','content':[content]})
            else: result.append({'role':'tool','tool_call_id':item['call_id'],'content':item['output']})
        # Canonical text/tool items duplicate provider_message; never send twice.
    return result


def encode(payload, protocol):
    if protocol == 'responses': return payload
    common = {'model':payload['model'], 'messages':messages(payload['input'], protocol), 'max_tokens':payload['max_output_tokens']}
    if protocol == 'anthropic':
        result={**common, 'system':payload['instructions']}
        if payload['tools']:result['tools']=[{'name':t['name'],'description':t['description'],'input_schema':t['parameters']} for t in payload['tools']]
        return result
    common['messages'].insert(0, {'role':'system','content':payload['instructions']})
    if payload['tools']:common['tools']=[{'type':'function','function':{k:t[k] for k in ('name','description','parameters')}} for t in payload['tools']]
    return common


def decode(data, protocol):
    if protocol == 'responses': return data
    try:
        if protocol == 'anthropic':
            blocks = data['content']
            if not isinstance(blocks, list): raise ValueError()
            output = [{'type':'provider_message','message':{'role':'assistant','content':blocks}}]
            for block in blocks:
                if block['type'] == 'text': output.append({'type':'message','content':[{'type':'output_text','text':block['text']}]})
                elif block['type'] == 'tool_use': output.append({'type':'function_call','name':block['name'],'call_id':block['id'],'arguments':json.dumps(block['input'])})
        else:
            source = data['choices'][0]['message']
            # Preserve reasoning and tool-call signatures for providers that require
            # them on follow-up turns, without exposing them in the UI/history DB.
            message = {k:source[k] for k in ('content','tool_calls','reasoning_content') if k in source}
            message['role'] = 'assistant'
            output = [{'type':'provider_message','message':message}]
            if isinstance(source.get('content'), str): output.append({'type':'message','content':[{'type':'output_text','text':source['content']}]})
            for call in source.get('tool_calls') or []:
                output.append({'type':'function_call','name':call['function']['name'],'call_id':call['id'],'arguments':call['function']['arguments']})
        return {'output':output}
    except (KeyError, IndexError, TypeError, ValueError):
        raise ManagerError('The provider returned an unsupported response. Choose a text model with tool calling.') from None
