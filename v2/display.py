"""Presentation labels for the bounded 2025 research model.

These are explanatory labels. The RDF identifiers and rule semantics remain unchanged.
"""
import re
from urllib.parse import urlsplit, unquote

FORMS = {
 '1040':'Form 1040','Sch 1':'Schedule 1','A':'Schedule A','D':'Schedule D',
 'E':'Schedule E','SE':'Schedule SE','8949':'Form 8949','8959':'Form 8959',
 '8960':'Form 8960','8995':'Form 8995','DIV':'Form 1099-DIV'
}
LINES = {
 '1040': {
  '1a':'Wages from W-2s','2b':'Taxable interest','3a':'Qualified dividends',
  '3b':'Ordinary dividends','7a':'Capital gain or loss','8':'Additional income',
  '9':'Total income','10':'Adjustments to income','11a':'Adjusted gross income',
  '12e':'Standard or itemized deduction','13a':'Qualified business income deduction',
  '13b':'Additional deductions','14':'Total deductions','15':'Taxable income',
  '16':'Income tax','17':'Additional tax from Schedule 2','18':'Tax before credits',
  '19':'Child tax and credit for other dependents','20':'Other nonrefundable credits',
  '21':'Total nonrefundable credits','22':'Tax after credits','23':'Other taxes',
  '24':'Total tax','25a':'W-2 federal withholding','25b':'1099 federal withholding',
  '25c':'Other federal withholding','25d':'Total federal withholding',
  '26':'Estimated tax payments','27a':'Earned income credit','28':'Additional child tax credit',
  '29':'Education credits','30':'Adoption credit','31':'Other payments and refundable credits',
  '32':'Total other payments and refundable credits','33':'Total payments'
 },
 'Sch 1':{'5':'Rental and pass-through income','10':'Total additional income'},
 'D':{'1b':'Short-term transactions from Form 8949','7':'Net short-term gain or loss',
      '8b':'Long-term transactions from Form 8949','13':'Capital gain distributions',
      '15':'Net long-term gain or loss','16':'Combined capital gain or loss'},
 'E':{'28':'Partnership and S corporation income and losses','30':'Income from pass-through activities',
      '32':'Total partnership and S corporation income or loss','41':'Total supplemental income or loss'},
 'A':{'3':'Medical deduction threshold','4':'Deductible medical expenses',
      '5e':'Deductible state and local taxes','17':'Total itemized deductions'},
 'SE':{'4a':'Net earnings subject to self-employment tax','6':'Total net self-employment earnings',
       '7':'Social Security wage base','8a':'Social Security wages','9':'Remaining Social Security wage base',
       '10':'Social Security portion of SE tax','11':'Medicare portion of SE tax',
       '12':'Total self-employment tax','13':'Deductible portion of SE tax'},
 '8959':{'6':'Medicare wages above threshold','7':'Additional Medicare tax on wages',
         '11':'Remaining Medicare threshold','12':'Self-employment earnings above threshold',
         '13':'Additional Medicare tax on self-employment earnings','18':'Combined Additional Medicare tax'},
 '8960':{'12':'Net investment income','13':'Modified adjusted gross income','15':'Income above NIIT threshold',
         '16':'Net investment income subject to tax','17':'Net investment income tax'},
 '8995':{'2':'Total qualified business income','4':'Total qualified business income after losses',
         '5':'QBI component','10':'Deduction before income limit','11':'Taxable income before QBI deduction',
         '12':'Net capital gain and qualified dividends','13':'Income available for QBI limit',
         '14':'QBI taxable-income limit','15':'Qualified business income deduction'}
}
CONCEPTS = {
 '8949 A':'Short-term covered securities gain or loss','8949 D':'Long-term covered securities gain or loss',
 'A proceeds':'Short-term sale proceeds','A negative basis':'Short-term cost basis (negative)',
 'D proceeds':'Long-term sale proceeds','D negative basis':'Long-term cost basis (negative)',
 'DIV 2a':'Capital gain distributions on Form 1099-DIV',
 'K1 ordinary':'Schedule K-1 ordinary business income','K1 guaranteed':'Schedule K-1 guaranteed payments',
 'Allowed rental':'Allowed rental income or loss','Rental reported loss':'Reported rental loss',
 'Rental after basis':'Rental loss after basis limit','Rental after at risk':'Rental loss after at-risk limit',
 'Rental allowed':'Rental loss after passive activity limit',
 'Active spouse SS wages':'Active spouse’s Social Security wages','Medicare wages':'Medicare wages',
 'SE eligible earnings':'Earnings eligible for self-employment tax',
 'MFJ Medicare threshold':'MFJ Additional Medicare tax threshold','MFJ NIIT threshold':'MFJ investment tax threshold',
 'QBI active after SE':'Active QBI after SE deduction','QBI active net':'Net active qualified business income',
 'QBI net gain':'Net capital gain for QBI limit','QBI eligible rental loss':'Rental loss eligible for QBI',
 'Taxable before QBI':'Taxable income before QBI deduction','AGI for deductions':'Adjusted gross income for deductions',
 'Standard base':'Base standard deduction','Standard addition':'Additional standard deduction',
 'Standard deduction':'Total standard deduction','SALT cap':'State and local tax deduction limit',
 'Deduction choice':'Larger eligible deduction'
}
OPERATIONS = {
 'sum':'Adds the listed inputs.','difference':'Subtracts the second input from the first.',
 'subtract_floor':'Subtracts the second input from the first, with a minimum of zero.',
 'minimum':'Uses the smallest listed amount.','maximum':'Uses the largest listed amount.',
 'nonnegative_minimum':'Uses the smallest amount, with a minimum of zero.',
 'positive':'Keeps the amount if positive, otherwise uses zero.',
 'twenty':'Calculates 20% of the input.','half':'Calculates half of the input.',
 'tax_mfj':'Uses the supported 2025 MFJ tax worksheet method. Special methods may require review.',
 'standard_base':'Returns the 2025 MFJ base standard deduction.',
 'standard_add':'Calculates the additional standard deduction from the reviewed count.',
 'salt_cap':'Calculates the 2025 state and local tax deduction limit from AGI.',
 'medical_floor':'Calculates the medical expense threshold from AGI.',
 'qbi_threshold':'Checks the supported Form 8995 income range.',
 'se_net':'Calculates supported net self-employment earnings.',
 'ss_cap':'Returns the 2025 Social Security wage base.',
 'med_cap':'Returns the 2025 MFJ Additional Medicare threshold.',
 'niit_cap':'Returns the 2025 MFJ net investment income tax threshold.',
 'ss_tax':'Calculates the Social Security portion of self-employment tax.',
 'med_tax':'Calculates the Medicare portion of self-employment tax.',
 'extra_med':'Calculates Additional Medicare tax on the applicable amount.',
 'niit':'Calculates net investment income tax on the applicable amount.'
}
SOURCE_NAMES = {
 'f1040':'Form 1040','i1040gi':'Form 1040 instructions','f1040s1':'Schedule 1',
 'f1040sd':'Schedule D','f1040se':'Schedule E','f1040sse':'Schedule SE',
 'f1040sa':'Schedule A','i1040sca':'Schedule A instructions','f8949':'Form 8949',
 'f8959':'Form 8959','f8960':'Form 8960','f8995':'Form 8995','i8995':'Form 8995 instructions',
 'i8582':'Form 8582 instructions','i1065sk1':'Partnership Schedule K-1 instructions'
}

def field_display(label):
    if label in CONCEPTS:
        return dict(name=CONCEPTS[label],reference=label,context='Tax concept')
    if label.startswith('Reviewed '):
        return dict(name=label[9:].capitalize(),reference=label,context='Reviewed input')
    match=re.fullmatch(r'(1040|Sch 1|A|D|E|SE|8949|8959|8960|8995|DIV) (\w+)',label)
    if match:
        form,line=match.groups()
        name=LINES.get(form,{}).get(line)
        ref=FORMS[form]+' · '+('box ' if form=='DIV' else 'line ' if line[0].isdigit() else 'section ')+line
        return dict(name=name or ref,reference=ref,context=FORMS[form])
    return dict(name=label,reference=label,context='Tax concept')

def source_display(url):
    if not url.startswith('https://'):
        return dict(name='Synthetic source '+url.rsplit(':',1)[-1],reference='Synthetic evidence',context='Demo data')
    parsed=urlsplit(url)
    filename=unquote(parsed.path.rsplit('/',1)[-1])
    code=filename.split('--')[0]
    name=SOURCE_NAMES.get(code,filename)
    page=re.search(r'(?:^|&)page=(\d+)',parsed.fragment)
    ref='2025 · '+('page '+page.group(1) if page else 'publication')
    return dict(name=name,reference=ref,context='IRS citation')

def rule_display(output_label,operation):
    field=field_display(output_label)
    return dict(name='Rule for '+field['name'],reference=field['reference'],
                context='Candidate calculation rule',
                description=OPERATIONS.get(operation,'Calculation operation requires review.'))
