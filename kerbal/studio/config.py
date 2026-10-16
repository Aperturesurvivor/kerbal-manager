"""A small source-preserving reader for KSP's ordered ConfigNode files.

Offsets refer to decoded UTF-8 source, never normalized or reconstructed text.
Unknown nodes and repeated values remain in their original order and bytes.
"""
from dataclasses import dataclass, field
import re
from ..files import ManagerError

MAX_INPUT = 16 * 1024**2


@dataclass
class Value:
    name: str
    text: str
    start: int
    end: int


@dataclass
class Node:
    name: str
    start: int = 0
    end: int = 0
    close: int = 0
    entries: list = field(default_factory=list)

    def values(self, name):
        return [v for v in self.entries if isinstance(v, Value) and v.name == name]

    def get(self, name, default=None):
        values = self.values(name)
        return values[0].text if values else default

    def children(self, name=None):
        return [n for n in self.entries if isinstance(n, Node) and (name is None or n.name == name)]


class ConfigDocument:
    def __init__(self, data, text, root, encoding='utf-8'):
        self.data, self.text, self.root = data, text, root
        self.encoding = encoding
        self.newline = '\r\n' if '\r\n' in text else '\n'

    @classmethod
    def parse(cls, data):
        if len(data) > MAX_INPUT: raise ManagerError('Configuration exceeds the 16 MiB limit.')
        encoding='utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8'
        try: text = data.decode(encoding)
        except UnicodeDecodeError:
            encoding='cp1252'
            try:text=data.decode(encoding)
            except UnicodeDecodeError as error:raise ManagerError('Configuration text encoding is unsupported.') from error
        if '\0' in text: raise ManagerError('Configuration contains binary data.')
        root = Node('', 0, len(text), len(text)); stack = [root]; pending = None
        offset = 0; count = 0
        for line in text.splitlines(keepends=True):
            # An inline comment begins at // after whitespace, not in https://.
            visible = re.split(r'(?<!\S)//', line, maxsplit=1)[0]
            stripped = visible.strip('\ufeff \t\r\n')
            if not stripped: offset += len(line); continue
            leading = len(visible)-len(visible.lstrip('\ufeff \t'))
            if '=' in stripped and not stripped.startswith(('{','}')):
                eq = visible.index('='); raw = visible[eq+1:]
                value = raw.strip(' \t\r\n'); start = offset+eq+1+len(raw)-len(raw.lstrip(' \t'))
                stack[-1].entries.append(Value(visible[:eq].strip('\ufeff \t'), value, start, start+len(value)))
            else:
                for match in re.finditer(r'[^{}]+|[{}]', stripped):
                    token = match.group().strip()
                    if not token: continue
                    pos = offset+leading+match.start()
                    if token == '{':
                        if pending is None: raise ManagerError('Configuration has an unnamed node.')
                        name, start = pending; node = Node(name, start)
                        stack[-1].entries.append(node); stack.append(node); pending = None
                        if len(stack)>129: raise ManagerError('Configuration nesting exceeds 128 levels.')
                    elif token == '}':
                        if len(stack)==1 or pending is not None: raise ManagerError('Configuration braces do not match.')
                        node=stack.pop(); node.close=pos; node.end=pos+1
                    else:
                        if pending is not None: raise ManagerError('Configuration node is missing an opening brace.')
                        pending=(token,pos)
            count += 1
            if count>500000: raise ManagerError('Configuration has too many entries.')
            offset += len(line)
        if len(stack)!=1 or pending is not None: raise ManagerError('Configuration braces do not match.')
        return cls(data,text,root,encoding)

    def to_bytes(self): return self.data

    def patch(self, edits):
        result=self.text; last=len(result)+1
        for start,end,value in sorted(edits,key=lambda e:(e[0],e[1]),reverse=True):
            if not 0<=start<=end<=len(self.text) or end>last: raise ManagerError('Conflicting document edits.')
            result=result[:start]+str(value)+result[end:]; last=start
        try:return result.encode(self.encoding)
        except UnicodeEncodeError as error:raise ManagerError('This name cannot be represented in the original craft encoding.') from error

    def set_value(self, node, name, value):
        if any(c in str(value) for c in '\r\n\0'): raise ManagerError('A setting must occupy one line.')
        entries=node.values(name)
        if len(entries)>1: raise ManagerError('This repeated setting cannot be edited safely.')
        if entries: return (entries[0].start, entries[0].end, str(value))
        if node is self.root: return (node.end,node.end,self.newline+name+' = '+str(value)+self.newline)
        return (node.close,node.close,'\t'+name+' = '+str(value)+self.newline)
