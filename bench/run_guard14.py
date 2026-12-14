"""Run one R14 policy checkout against the frozen fixture; no model client."""
import importlib.util,json,sys
from pathlib import Path

harness=Path(__file__).with_name('guard14.py')
spec=importlib.util.spec_from_file_location('guard14',harness);mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
root=Path(sys.argv[1]);target=Path(sys.argv[2]);out=Path(sys.argv[3])
from czengine import complete13
assert Path(complete13.__file__).resolve().parent.parent==target.resolve(),(complete13.__file__,target)
result=mod.run(root,target)
out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
print(out,len(result['rows']),result['controller'])
