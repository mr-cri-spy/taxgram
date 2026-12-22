"""2025 MFJ standard and restricted Schedule A comparison.
Category inputs must already satisfy eligibility and category-specific limits.
"""
RULES={
 'Standard base':('standard_base',[],'i1040gi',33),
 'Standard addition':('standard_add',['Reviewed age blind count'],'i1040gi',33),
 'Standard deduction':('sum',['Standard base','Standard addition'],'i1040gi',33),
 'A 3':('medical_floor',['AGI for deductions'],'f1040sa',1),
 'A 4':('subtract_floor',['Reviewed medical expenses','A 3'],'f1040sa',1),
 'SALT cap':('salt_cap',['AGI for deductions'],'i1040sca',7),
 'A 5e':('minimum',['Reviewed SALT paid','SALT cap'],'f1040sa',1),
 'A 17':('sum',['A 4','A 5e','Reviewed mortgage deduction','Reviewed charity deduction',
                'Reviewed other itemized'],'f1040sa',2),
 'Deduction choice':('maximum',['Standard deduction','A 17'],'f1040',2),
}
