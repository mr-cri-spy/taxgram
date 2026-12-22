"""Restricted Form 8995, no REIT/PTP, carryovers or cooperative adjustments."""
RULES={
 'QBI active after SE':('difference',['K1 ordinary','Reviewed QBI SE deduction'],'f8995',1),
 'QBI active net':('difference',['QBI active after SE','Reviewed QBI other deductions'],'f8995',1),
 '8995 2':('difference',['QBI active net','QBI eligible rental loss'],'f8995',1),
 '8995 4':('positive',['8995 2'],'f8995',1),
 '8995 5':('twenty',['8995 4'],'f8995',1),
 '8995 10':('sum',['8995 5'],'f8995',1),
 '8995 11':('qbi_threshold',['Taxable before QBI'],'f8995',1),
 'QBI net gain':('nonnegative_minimum',['D 15','D 16'],'f8995',1),
 '8995 12':('sum',['QBI net gain','1040 3a'],'f8995',1),
 '8995 13':('subtract_floor',['8995 11','8995 12'],'f8995',1),
 '8995 14':('twenty',['8995 13'],'f8995',1),
 '8995 15':('minimum',['8995 10','8995 14'],'f8995',1),
}
