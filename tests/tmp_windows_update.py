import base64, importlib.util, os, re, subprocess as sp, sys, time
from pathlib import Path
R = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("m", R / "scripts/make-appcast.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
_openssl = m.openssl
def openssl(key, *a):  # native Windows openssl has no /dev/stdin
    (R / "tmp.pem").write_bytes(key); return _openssl(key, *[str(R / "tmp.pem") if x == "/dev/stdin" else x for x in a])
m.openssl = openssl
C, K, O = R / "CMakeLists.txt", R / "tmp.key", R / "update-test"
if sys.argv[1] == "prepare":
    s = base64.b64encode(os.urandom(32)).decode(); K.write_text(s)
    pub = base64.b64encode(m.openssl(m.private_key_pem(s), "pkey", "-pubout", "-outform", "DER")[-32:]).decode()
    t = C.read_text(encoding="utf-8").replace("@@PUBKEY@@", pub)
    t = re.sub(r'(LGM_UPDATE_FEED_BASE ")[^"]+', r"\1http://127.0.0.1:8000", t)
    C.write_text(t, encoding="utf-8"); sys.exit()
O.mkdir(exist_ok=True); dist = R / "dist"
m.FEEDS = {"appcast-windows.xml": m.FEEDS["appcast-windows.xml"]}
m.make_feeds("0.6.0", dist, "<p>Test notes</p>", K.read_text(),
             C.read_text(encoding="utf-8").replace("VERSION 0.5.1", "VERSION 0.6.0"))
f = dist / "appcast-windows.xml"
f.write_text(f.read_text().replace(m.DOWNLOADS + "/v0.6.0", "http://127.0.0.1:8000")
             .replace('"/SILENT"', f'"/SILENT /LOG={O / "setup.log"}"'))
print(f.read_text())
srv = sp.Popen([sys.executable, "-m", "http.server", "8000", "--bind", "127.0.0.1", "-d", str(dist)], stderr=open(O / "http.log", "w"))
sp.run([str(dist / "LGM-0.6.0-win64-setup.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES"], check=True)
def pids():
    out = sp.run(["tasklist", "/FI", "IMAGENAME eq LGM.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    return [int(x) for x in re.findall(r'"LGM.exe","(\d+)"', out)]
time.sleep(4); print("reopened after first silent install:", pids())
for p in pids(): sp.run(["taskkill", "/F", "/PID", str(p)])
app = sp.Popen([r"C:\Program Files\LGM\LGM.exe"]); print("old pid", app.pid)
PS = r'''
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Windows.Forms,System.Drawing
$A=[System.Windows.Automation.AutomationElement]
$c=New-Object System.Windows.Automation.PropertyCondition($A::ProcessIdProperty,%d)
$n=0
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);'
foreach($i in 1..60){
 if($i -in 5,20){
  $r=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;$bm=New-Object System.Drawing.Bitmap $r.Width,$r.Height
  [System.Drawing.Graphics]::FromImage($bm).CopyFromScreen(0,0,0,0,$bm.Size);$bm.Save("$pwd\update-test\at$i.png")
  foreach($w in $A::RootElement.FindAll('Children',[System.Windows.Automation.Condition]::TrueCondition)){
   Write-Output ("window: "+$w.Current.ProcessId+" "+$w.Current.ClassName+" / "+$w.Current.Name)
   if($w.Current.ProcessId -eq %d){foreach($e in $w.FindAll('Descendants',[System.Windows.Automation.Condition]::TrueCondition)){
    if($e.Current.ClassName -match 'Button|wx|32770'){Write-Output ("   "+$e.Current.ControlType.ProgrammaticName+" "+$e.Current.ClassName+" / "+$e.Current.Name)}}}}}
 foreach($w in $A::RootElement.FindAll('Children',$c)){
  $b=New-Object System.Windows.Automation.PropertyCondition($A::ClassNameProperty,'Button')
  foreach($e in $w.FindAll('Descendants',$b)){
   if($e.Current.Name -match 'Install' -and $e.Current.IsEnabled){
    $r=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;$bm=New-Object System.Drawing.Bitmap $r.Width,$r.Height
    [System.Drawing.Graphics]::FromImage($bm).CopyFromScreen(0,0,0,0,$bm.Size);$n++;$bm.Save("$pwd\update-test\step$n.png")
    Write-Output ("click: "+$w.Current.Name+" / "+$e.Current.Name)
    [void][W.U]::PostMessage([IntPtr]$e.Current.NativeWindowHandle,0xF5,[IntPtr]::Zero,[IntPtr]::Zero)
   }}}
 if(-not (Get-Process -Id %d -ErrorAction SilentlyContinue)){Write-Output 'old copy exited';break}
 Start-Sleep 1}
''' % (app.pid, app.pid, app.pid)
r = sp.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True, cwd=R); print(r.stdout, r.stderr)
for _ in range(60):
    if app.poll() is not None and pids(): break
    time.sleep(1)
new = pids(); print("exit code", app.poll(), "new pids", new); print((O / "http.log").read_text())
log = O / "setup.log"; print(log.read_text(errors="replace")[-1500:] if log.exists() else "no setup log")
srv.terminate()
assert app.poll() is not None and new and app.pid not in new and "Installation process succeeded" in log.read_text(errors="replace")
print("PASS")
