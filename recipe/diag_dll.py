"""Diagnostic (debug branch only): which DLL does escriptcpp.pyd fail to load?"""
import os, sys, glob, subprocess, shutil

PREFIX = os.environ["PREFIX"]
LIB_BIN = os.path.join(PREFIX, "Library", "bin")
PYD_DIR = os.path.join(PREFIX, "esys", "escriptcore")
print("===== DIAG python", sys.version)
for k in sorted(os.environ):
    if "DLL" in k.upper() or k.upper().startswith("CONDA_DLL"):
        print("env", k, "=", os.environ[k])
print("dumpbin:", shutil.which("dumpbin"))

def deps(path):
    out = subprocess.run(["dumpbin", "/nologo", "/dependents", path],
                         capture_output=True, text=True).stdout
    names, on = [], False
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("Image has the following dependencies"):
            on = True
            continue
        if on:
            if s.lower().endswith(".dll"):
                names.append(s)
            elif s.startswith("Summary") or (names and not s):
                break
    return names

SEARCH = [PYD_DIR, os.path.join(PREFIX, "bin"), LIB_BIN, PREFIX,
          os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")]

def where(name):
    return [d for d in SEARCH if os.path.isfile(os.path.join(d, name))]

seen = set()
def walk(path, depth=0):
    for name in deps(path):
        if name.lower() in seen or name.lower().startswith(("api-ms-", "ext-ms-")):
            continue
        seen.add(name.lower())
        found = where(name)
        print("  " * depth + "%-40s %s" % (name, found if found else "*** NOT FOUND in " + str(SEARCH)))
        for d in found[:1]:
            if os.path.normcase(d).startswith(os.path.normcase(PREFIX)):
                walk(os.path.join(d, name), depth + 1)

for pyd in glob.glob(os.path.join(PYD_DIR, "*.pyd")):
    print("===== DIAG dependencies of", pyd)
    walk(pyd)

code = "import sys; sys.path.insert(0, r'%s'); %s import esys.escriptcore.escriptcpp; print('IMPORT OK')"
for label, pre in [
        ("plain", ""),
        ("add_dll_directory(PREFIX\\bin)", "import os; os.add_dll_directory(r'%s');" % os.path.join(PREFIX, "bin")),
        ("add_dll_directory(PREFIX\\bin, Library\\bin)",
         "import os; os.add_dll_directory(r'%s'); os.add_dll_directory(r'%s');" % (os.path.join(PREFIX, "bin"), LIB_BIN))]:
    r = subprocess.run([sys.executable, "-c", code % (PREFIX, pre)], capture_output=True, text=True)
    print("===== DIAG import test (%s): rc=%d" % (label, r.returncode))
    print((r.stdout + r.stderr).strip()[-1500:])
