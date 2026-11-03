import json
import subprocess
import sys
import unittest
from kerbal.mcp import MCP


class MCPTests(unittest.TestCase):
    def test_stdio_lifecycle_preserves_legacy_readers_and_marks_proposals(self):
        messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'}]
        result=subprocess.run([sys.executable,'-m','kerbal.mcp'],input=''.join(json.dumps(m)+'\n' for m in messages),capture_output=True,text=True,check=True)
        responses=[json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(responses),2)
        self.assertEqual(responses[0]['result']['protocolVersion'],'2025-11-25')
        tools=responses[1]['result']['tools']
        self.assertEqual(len([t for t in tools if t['name'].startswith('ksp_')]),6)
        writes=[t['name'] for t in tools if not t['annotations']['readOnlyHint']]
        self.assertEqual(writes,['vector_queue_mod'])
        self.assertTrue(next(t for t in tools if t['name']=='vector_queue_mod')['annotations']['idempotentHint'])
    def test_tools_validate_arguments_and_use_actual_local_data(self):
        server=MCP(fetch=lambda route:{'route':route})
        result=server.call('ksp_search_mods',{'query':'Waterfall','profile':'test'})
        self.assertIn('q=Waterfall',result['route'])
        with self.assertRaises(ValueError):server.call('ksp_search_mods',{'offset':-1})
        with self.assertRaises(KeyError):server.call('delete_everything',{})
        self.assertIsNone(server.handle({'jsonrpc':'2.0','method':'notifications/initialized'}))


if __name__=='__main__':unittest.main()
