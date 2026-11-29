import sys, re
from pathlib import Path
sys.path.insert(0, '/home/gireesh/task-factory')
from factory.validation.mutations import make_mutants, off_by_one

test_impl = '''// fractional digits of the shortest round-trip form, exponent notation included
function countDecimals(value: number): number {
  const str = String(Math.abs(value));
  const [mantissa, expStr] = str.split(" e)
