import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import serve
class ProxyTest(unittest.TestCase):
 def test_curl_success_and_failure(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'curl';p.write_text('#!/bin/sh\nprintf \'%s\' \'{"rooms":[]}\'\n');p.chmod(0o700)
   with patch.object(serve.shutil,'which',return_value=str(p)):
    self.assertEqual(json.loads(serve.directory()),{'rooms':[]})
    p.write_text('#!/bin/sh\necho "TLS error" >&2\nexit 60\n')
    with self.assertRaises(RuntimeError) as exc:serve.directory()
    self.assertEqual(serve.error_reason(exc.exception),'curl exit 60')
    p.write_text('#!/bin/sh\nhead -c 262145 /dev/zero\n')
    with self.assertRaises(ValueError):serve.directory()
 def test_nim_patch(self):
  sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'deploy'))
  from KCIA_enable_public_directory_cors import transform
  sample='proc directoryHandler(request:Request) {.gcsafe.} =\n    request.respond(200,headers,$(%*{"rooms":resultRows,"limit":MaxListedRooms}))\n\nproc upgradeHandler(request:Request) =\n  discard\n'
  new=transform(sample);self.assertIn('headers["Access-Control-Allow-Origin"]="*"',new);self.assertEqual(transform(new),new);self.assertEqual(sample.split('proc upgradeHandler')[1],new.split('proc upgradeHandler')[1])
if __name__=='__main__':unittest.main()
