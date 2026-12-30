from pathlib import Path
import subprocess
root=Path('app')
with open('remove.nsh','w',encoding='utf-8-sig') as f:
 for p in sorted(root.rglob('*'),key=lambda p:-len(p.parts)):
    op='RMDir' if p.is_dir() else 'Delete'
    print(op+' "$INSTDIR\\'+str(p.relative_to(root)).replace('/','\\')+'"',file=f)
subprocess.run(['makensis','-V3','-INPUTCHARSET','UTF8','setup.nsi'],check=True)
