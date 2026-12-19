"""Run without touching real saves: python3 test_manager.py."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import urllib.request
import urllib.error

import manager as m

class TestManager(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.saves = self.root / "Zomboid" / "Saves" / "Sandbox"
        self.backup = self.root / "Zomboid" / "Backup"
        self.saves.mkdir(parents=True)
        self.backup.mkdir()
        self.patch = patch.multiple(m, SAVES=self.saves, BACKUP=self.backup, LANGUAGE="it")
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(patch.stopall)
        self.save = self.saves / "Partita con spazi è"
        self.save.mkdir()
        (self.save / "map").mkdir()
        (self.save / "map" / "a.bin").write_bytes(b"prima versione")
        (self.save / "players.db").write_bytes(b"personaggio")
        (self.save / "empty").mkdir()
        self.progress = lambda *args:None

    def test_backup_restore_and_safety(self):
        a = m.make_backup(self.save.name,self.progress)
        b = m.make_backup(self.save.name,self.progress)
        self.assertNotEqual(a["id"],b["id"])
        self.assertEqual(len(m.backup_list()),2)
        (self.save / "map" / "a.bin").write_bytes(b"seconda versione")
        (self.save / "nuovo.bin").write_bytes(b"extra")
        m.restore_backup(a["id"], self.progress)
        self.assertEqual((self.save / "map" / "a.bin").read_bytes(),b"prima versione")
        self.assertFalse((self.save / "nuovo.bin").exists())
        self.assertTrue((self.save / "empty").is_dir())
        safety = [x for x in m.backup_list() if x["kind"]=="sicurezza"][0]
        self.assertEqual((self.backup/safety["id"]/"save"/"nuovo.bin").read_bytes(),b"extra")
        self.assertEqual((self.backup/safety["id"]/"save"/"map"/"a.bin").read_bytes(),b"seconda versione")
        m.delete_backup(b["id"])
        self.assertEqual(len(m.backup_list()),2)
        self.assertTrue(self.save.exists())

    def test_restore_missing_original(self):
        a=m.make_backup(self.save.name,self.progress)
        m.shutil.rmtree(self.save)
        m.restore_backup(a["id"],self.progress)
        self.assertTrue((self.save/"players.db").exists())
        self.assertEqual(len(m.backup_list()),1)

    def test_traversal_and_symlink(self):
        with self.assertRaises(ValueError): m.make_backup("../x",self.progress)
        try:
            (self.save/"link").symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest("Symlink creation unavailable on this system")
        with self.assertRaises(ValueError): m.make_backup(self.save.name,self.progress)
        self.assertEqual(list(self.backup.iterdir()),[])

    def test_corrupted_size_no_overwrite(self):
        a=m.make_backup(self.save.name,self.progress)
        (self.backup/a["id"]/"save"/"players.db").write_bytes(b"!")
        with self.assertRaises(OSError): m.restore_backup(a["id"],self.progress)
        self.assertEqual((self.save/"players.db").read_bytes(),b"personaggio")
        self.assertFalse(any(x.name.startswith(".restore-") for x in self.saves.iterdir()))

    def test_game_process_does_not_block(self):
        # Simulate the executable name previously recognized as a running game.
        game = subprocess.Popen([sys.executable,"-c","import time; time.sleep(30)"])
        try:
            self.assertIsNone(game.poll())
            a = m.make_backup(self.save.name, self.progress)
            (self.save/"players.db").write_bytes(b"new")
            m.restore_backup(a["id"], self.progress)
            self.assertEqual((self.save/"players.db").read_bytes(), b"personaggio")
            self.assertIsNone(game.poll())
            self.assertEqual(len(m.backup_list()), 2)
        finally:
            game.terminate()
            game.wait()

    def test_changed_save_still_blocked(self):
        original = m.shutil.copy2
        def changing_copy(src, dst):
            result = original(src, dst)
            src.write_bytes(b"modified during copy")
            return result
        with patch.object(m.shutil, "copy2", changing_copy):
            with self.assertRaisesRegex(OSError, "cambiato durante la copia"):
                m.make_backup(self.save.name, self.progress)
        self.assertEqual(m.backup_list(), [])

    def test_rollback_on_rename_error(self):
        a=m.make_backup(self.save.name,self.progress)
        (self.save/"players.db").write_bytes(b"new")
        original=Path.rename
        def fail_stage(p,target):
            if p.name.startswith(".restore-"):
                raise OSError("simulated failure")
            return original(p,target)
        with patch.object(Path,"rename",fail_stage):
            with self.assertRaises(OSError):m.restore_backup(a["id"],self.progress)
        self.assertEqual((self.save/"players.db").read_bytes(),b"new")
        self.assertTrue(any(x["kind"]=="sicurezza" for x in m.backup_list()))

    def test_delete_all_safety_only(self):
        manual=m.make_backup(self.save.name,self.progress)
        a=m.make_backup(self.save.name,self.progress,"sicurezza")
        b=m.make_backup(self.save.name,self.progress,"sicurezza")
        unrelated=self.backup/"Cartella estranea"
        unrelated.mkdir()
        (unrelated/"file.txt").write_text("non toccare")
        with self.assertRaises(ValueError):
            m.delete_backup(manual["id"],expected_kind="sicurezza")
        status=m.delete_all_safety(self.progress)
        self.assertIn("Eliminati 2",status)
        self.assertEqual([x["id"] for x in m.backup_list()],[manual["id"]])
        self.assertFalse((self.backup/a["id"]).exists())
        self.assertFalse((self.backup/b["id"]).exists())
        self.assertTrue((unrelated/"file.txt").exists())
        self.assertEqual((self.save/"players.db").read_bytes(),b"personaggio")
        self.assertIn("Non ci sono",m.delete_all_safety(self.progress))

    def test_rename_keeps_original_restore_path(self):
        original=m.make_backup(self.save.name,self.progress)
        folder=self.backup/original["id"]
        label="Prima dell'assalto – giorno 15"
        m.rename_backup(original["id"],label)
        renamed=m.backup_list()[0]
        self.assertEqual(renamed["display_name"],label)
        self.assertEqual(renamed["name"],self.save.name)
        self.assertEqual(renamed["id"],original["id"])
        self.assertEqual(renamed["created"],original["created"])
        self.assertTrue(folder.is_dir())
        (self.save/"players.db").write_bytes(b"later")
        m.restore_backup(original["id"],self.progress)
        self.assertEqual((self.save/"players.db").read_bytes(),b"personaggio")
        self.assertFalse((self.saves/label).exists())
        self.assertTrue(any(x["kind"]=="sicurezza" for x in m.backup_list()))

    def test_rename_validation_and_atomic_failure(self):
        original=m.make_backup(self.save.name,self.progress)
        safety=m.make_backup(self.save.name,self.progress,"sicurezza")
        for value in ("   ","x"*121,"line\nbreak",None):
            with self.assertRaises(ValueError):
                m.rename_backup(original["id"],value)
        with self.assertRaises(ValueError):
            m.rename_backup(safety["id"],"new")
        with patch.object(m.os,"replace",side_effect=OSError("simulated failure")):
            with self.assertRaises(OSError):
                m.rename_backup(original["id"],"new")
        self.assertNotIn("display_name",m.read_backup(original["id"])[0])
        self.assertFalse(list((self.backup/original["id"]).glob(".backup-name-*")))

    def test_bulk_delete_http(self):
        manual=m.make_backup(self.save.name,self.progress)
        m.make_backup(self.save.name,self.progress,"sicurezza")
        env=dict(os.environ, PZBM_HOME=str(self.root), PZBM_CONFIG_DIR=str(self.root/"config"), LANG="it_IT.UTF-8")
        p=subprocess.Popen([sys.executable,str(Path(m.__file__).resolve()),"--no-browser"],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            base,token=p.stdout.readline().strip().rsplit("/",1)
            def api(path, body=None):
                data=json.dumps(body).encode() if body is not None else None
                req=urllib.request.Request(base+path,data=data,headers={"X-Backup-Token":token,"Content-Type":"application/json"})
                return json.load(urllib.request.urlopen(req,timeout=5))
            self.assertTrue(api("/api/action",{"action":"rename","name":manual["id"],"new_name":"Checkpoint personalizzato"})["ok"])
            for i in range(100):
                job=api("/api/status")
                if not job["running"]:
                    break
                time.sleep(.05)
            self.assertTrue(job["ok"],job)
            renamed=next(x for x in api("/api/list")["backups"] if x["id"]==manual["id"])
            self.assertEqual(renamed["display_name"],"Checkpoint personalizzato")
            self.assertEqual(renamed["name"],self.save.name)
            self.assertTrue(api("/api/action",{"action":"delete_all_safety","name":manual["id"]})["ok"])
            for i in range(100):
                job=api("/api/status")
                if not job["running"]:
                    break
                time.sleep(.05)
            self.assertTrue(job["ok"],job)
            self.assertFalse(job["running"])
            self.assertEqual([x["id"] for x in api("/api/list")["backups"]],[manual["id"]])
            self.assertTrue(api("/api/quit",{})["ok"])
            self.assertEqual(p.wait(timeout=5),0)
        finally:
            if p.poll() is None:p.kill();p.wait()
            p.stdout.close();p.stderr.close()

    def test_settings_custom_paths_persistence_and_english(self):
        new_backup=self.root/"External disk"/"PZ copies"
        new_saves=self.root/"Custom"/"Sandbox"
        new_save=new_saves/self.save.name
        new_save.mkdir(parents=True)
        (new_save/"players.db").write_bytes(b"custom-original")
        old=m.make_backup(self.save.name,self.progress)
        env=dict(os.environ,PZBM_HOME=str(self.root),PZBM_CONFIG_DIR=str(self.root/"config"),LANG="it_IT.UTF-8")
        def launch():
            p=subprocess.Popen([sys.executable,str(Path(m.__file__).resolve()),"--no-browser"],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            base,token=p.stdout.readline().strip().rsplit("/",1)
            def api(path,body=None):
                raw=json.dumps(body).encode() if body is not None else None
                req=urllib.request.Request(base+path,data=raw,headers={"X-Backup-Token":token,"Content-Type":"application/json"})
                return json.load(urllib.request.urlopen(req,timeout=5))
            return p,api
        def stop(p,api):
            api("/api/quit",{})
            self.assertEqual(p.wait(timeout=5),0)
            p.stdout.close();p.stderr.close()
        def run(api,action,name):
            api("/api/action",{"action":action,"name":name})
            for _ in range(100):
                job=api("/api/status")
                if not job["running"]:
                    self.assertTrue(job["ok"],job);return job
                time.sleep(.05)
            self.fail("Job timed out")
        p,api=launch()
        try:
            with self.assertRaises(urllib.error.HTTPError):
                api("/api/settings",{"language":"en","saves":str(new_saves),"backup":str(new_saves/"inside")})
            self.assertEqual(api("/api/settings")["backup"],str(self.backup.resolve()))
            self.assertTrue(api("/api/settings",{"language":"en","saves":str(new_saves),"backup":str(new_backup)})["ok"])
            data=api("/api/list")
            self.assertEqual(data["language"],"en")
            self.assertEqual(data["backupPath"],str(new_backup.resolve()))
            self.assertEqual(data["backups"],[])
            result=run(api,"backup",self.save.name)
            self.assertIn("Backup completed",result["message"])
            backup=api("/api/list")["backups"][0]
            self.assertTrue((new_backup/backup["id"]/"save"/"players.db").exists())
            self.assertTrue((self.backup/old["id"]).exists())
            (new_save/"players.db").write_bytes(b"changed")
            self.assertIn("Save restored",run(api,"restore",backup["id"])["message"])
            self.assertEqual((new_save/"players.db").read_bytes(),b"custom-original")
            stop(p,api)
            p,api=launch()
            self.assertEqual(api("/api/settings")["language"],"en")
            self.assertEqual(api("/api/settings")["backup"],str(new_backup.resolve()))
            self.assertEqual(len(api("/api/list")["backups"]),2)
            api("/api/settings",{"language":"it","saves":str(self.saves),"backup":str(self.backup)})
            self.assertEqual([x["id"] for x in api("/api/list")["backups"]],[old["id"]])
            stop(p,api)
        finally:
            if p.poll() is None:p.kill();p.wait()
            if not p.stdout.closed:p.stdout.close()
            if not p.stderr.closed:p.stderr.close()

    def test_http(self):
        env=dict(os.environ, PZBM_HOME=str(self.root), PZBM_CONFIG_DIR=str(self.root/"config"), LANG="it_IT.UTF-8")
        p=subprocess.Popen([sys.executable,str(Path(m.__file__).resolve()),"--no-browser"],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            url=p.stdout.readline().strip()
            self.assertTrue(url.startswith("http://127.0.0.1:"))
            base,token=url.rsplit("/",1)
            html=urllib.request.urlopen(url).read().decode()
            self.assertIn(token,html)
            self.assertNotIn("__TOKEN__",html)
            self.assertIn('<h1>PZ Backup Manager</h1>',html)
            self.assertNotIn('src="/logo.webp"',html)
            self.assertIn('href="/logo.png"',html)
            for name, mime, path in (("logo.webp","image/webp",m.LOGO_WEBP),("logo.png","image/png",m.LOGO_PNG)):
                with urllib.request.urlopen(base+"/"+name) as asset:
                    self.assertEqual(asset.headers.get_content_type(),mime)
                    self.assertIn("img-src 'self'",asset.headers["Content-Security-Policy"])
                    self.assertEqual(asset.read(),path.read_bytes())
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(base+"/api/list")
            self.assertEqual(e.exception.code,403)
            req=urllib.request.Request(base+"/api/list",headers={"X-Backup-Token":token})
            data=json.load(urllib.request.urlopen(req))
            self.assertEqual(data["saves"][0]["name"],self.save.name)
            self.assertNotIn("running",data)
            self.assertEqual(data["version"],"2.1.0")
            self.assertIn("menu principale",html)
            self.assertNotIn("data.running",html)
            req=urllib.request.Request(base+"/api/quit",data=b"{}",headers={"X-Backup-Token":token,"Content-Type":"application/json"})
            self.assertTrue(json.load(urllib.request.urlopen(req))["ok"])
            self.assertEqual(p.wait(timeout=5),0)
        finally:
            if p.poll() is None:p.kill();p.wait()
            p.stdout.close();p.stderr.close()

if __name__=="__main__":
    unittest.main(verbosity=2)
