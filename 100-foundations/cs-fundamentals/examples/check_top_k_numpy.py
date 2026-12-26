"""Check public NumPy partition contracts on owned local arrays; no timings."""
import json
import numpy as np
names = []
def verify(name, condition):
    assert condition, name
    names.append(name)
source = np.array([3, 1, 4, 2])
saved = source.copy()
result = np.partition(source, 1)
verify('partition returns an independent array', not np.shares_memory(source, result))
verify('copy API preserves input', np.array_equal(source, saved))
verify('requested index equals sorted rank', result[1] == np.sort(saved)[1])
verify('partition sides obey boundary', np.all(result[:1] <= result[1]) and np.all(result[2:] >= result[1]))
returned = source.partition(1)
verify('ndarray partition mutates and returns None', returned is None and source[1] == 2 and not np.array_equal(source, saved))
multi = np.partition(saved, [1, 3])
verify('multiple requested ranks', np.array_equal(multi[[1, 3]], np.sort(saved)[[1, 3]]))
print(json.dumps({'NumPy': np.__version__, 'named_NumPy_conditions': len(names), 'names': names,
                  'scope': 'Actual copy/in-place/rank/side API behavior; not an asymptotic or runtime benchmark.'}, indent=2))
