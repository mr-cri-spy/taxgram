"""Candidate 2025 Form 1040 calculation paths for the restricted MFJ case."""
RULES={
 '1040 10':('sum',['Reviewed adjustments'],'f1040',2),
 '1040 11a':('difference',['1040 9','1040 10'],'f1040',2),
 '1040 12e':('sum',['Reviewed deduction'],'f1040',2),
 '1040 13a':('sum',['Reviewed QBI deduction'],'f1040',2),
 '1040 13b':('sum',['Reviewed additional deduction'],'f1040',2),
 '1040 14':('sum',['1040 12e','1040 13a','1040 13b'],'f1040',2),
 '1040 15':('subtract_floor',['1040 11a','1040 14'],'f1040',2),
 '1040 16':('tax_mfj',['1040 15','1040 3a','QBI net gain'],'i1040gi',38),
 '1040 17':('sum',['Reviewed Schedule 2 line 3'],'f1040',2),
 '1040 18':('sum',['1040 16','1040 17'],'f1040',2),
 '1040 19':('sum',['Reviewed credits line 19'],'f1040',2),
 '1040 20':('sum',['Reviewed Schedule 3 line 8'],'f1040',2),
 '1040 21':('sum',['1040 19','1040 20'],'f1040',2),
 '1040 22':('subtract_floor',['1040 18','1040 21'],'f1040',2),
 '1040 23':('sum',['Reviewed other taxes'],'f1040',2),
 '1040 24':('sum',['1040 22','1040 23'],'f1040',2),
}
