"""Restricted partnership rental loss path. Eligibility requires documented review."""
RULES = {
 'Rental after basis': ('minimum',['Rental reported loss','Reviewed basis capacity'],'i8582',1),
 'Rental after at risk': ('minimum',['Rental after basis','Reviewed at risk capacity'],'i8582',1),
 'Rental allowed': ('minimum',['Rental after at risk','Reviewed passive income'],'i8582',1),
}
