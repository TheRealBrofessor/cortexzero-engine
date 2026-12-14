"""Run one policy checkout against the frozen guard fixture; no model client."""
import importlib.util,json,sys
from pathlib import Path

harness=Path('/home/bighomie/cz-ssd-study/round13/guards/bench/guard_trial.py')
spec=importlib.util.spec_from_file_location('guard_trial',harness);mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
root=Path(sys.argv[1]);target=Path(sys.argv[2]);out=Path(sys.argv[3])
from czengine import complete13
assert Path(complete13.__file__).resolve().parent.parent==target.resolve(),(complete13.__file__,target)
result=mod.run(root,target)
out.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
print(out,len(result['rows']),result['controller'])
