# Per-user engine config (this PC only): IncrediBuild is installed without a licence, so shader jobs sent to it never run.
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")
p = os.path.expandvars(r"%LOCALAPPDATA%\Unreal Engine\Engine\Config\UserEngine.ini")
os.makedirs(os.path.dirname(p), exist_ok=True)
old = open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""
add = ""
if "r.XGEShaderCompile" not in old:
    add += "\n[ConsoleVariables]\nr.XGEShaderCompile=0\nr.ShaderCompiler.AllowDistributedCompilation=0\n"
if add:
    open(p, "a", encoding="utf-8").write(add)
open(ROOT + r"/Saved/claude_out.txt", "w", encoding="utf-8").write(f"{p}\nexisted={bool(old)}\nadded={bool(add)}\n")
