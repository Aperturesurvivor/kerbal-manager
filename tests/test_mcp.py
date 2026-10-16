import json
import subprocess
import sys
import unittest
from kerbal.mcp import MCP


class MCPTests(unittest.TestCase):
    def test_stdio_lifecycle_and_read_only_tools(self):
        messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'}]
        result=subprocess.run([sys.executable,'-m','kerbal.mcp'],input=''.join(json.dumps(m)+'\n' for m in messages),capture_output=True,text=True,check=True)
        responses=[json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(responses),2)
        self.assertEqual(responses[0]['result']['protocolVersion'],'2025-11-25')
        self.assertEqual(len(responses[1]['result']['tools']),6)
        self.assertTrue(all(t['annotations']['readOnlyHint'] for t in responses[1]['result']['tools']))
    def test_tools_validate_arguments_and_use_actual_local_data(self):
        server=MCP(fetch=lambda route:{'route':route})
        result=server.call('ksp_search_mods',{'query':'Waterfall','profile':'test'})
        self.assertIn('q=Waterfall',result['route'])
        with self.assertRaises(ValueError):server.call('ksp_search_mods',{'offset':-1})
        with self.assertRaises(KeyError):server.call('delete_everything',{})
        self.assertIsNone(server.handle({'jsonrpc':'2.0','method':'notifications/initialized'}))


if __name__=='__main__':unittest.main()
