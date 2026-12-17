"""Line-level OPT05 planning prices, with explicit historical and estimated rows.
Copyright 2026 Jörg Harzmann. LicenseRef-ELENA-NC-1.0.
No supplier allocation, procurement or order is performed.
"""
from pathlib import Path
import csv, json, collections

FX = .94  # Planning assumption, never a live exchange-rate quote.

def load_prices(root):
    old = root / 'output/jlcpcb_smt04_angebotspruefung_20261216'
    prices = {}
    for p in sorted(old.glob('*/JLC_Zuordnung.csv')):
        for r in csv.DictReader(p.open(encoding='utf-8-sig')):
            try:
                qty, total = float(r['Procurement_Qty']), float(r['Raw_Total'])
            except (TypeError, ValueError):
                continue
            if r['Requested_MPN'] != r['Matched_MPN'] or qty <= 0 or total <= 0:
                continue
            unit = total / qty * FX
            mpn = r['Requested_MPN']
            if mpn not in prices or unit < prices[mpn][0]:
                prices[mpn] = (unit, 'JLC snapshot 2026-12-16; USD converted at planning FX', r['Product_Link'], 'Stock, allocation, attrition and current tier unconfirmed')
    for r in csv.DictReader((old/'DigiKey_Kalkulation_61_Positionen.csv').open(encoding='utf-8-sig')):
        try:
            unit = float(r['EUR_Stueck'])
        except (TypeError, ValueError):
            continue
        # Reject unavailable/MOQ-inflated offers, and packaging/part substitutions.
        if unit > 0 and r['MPN'] == r['DigiKey_MPN'] and r['Ausreichend_Lager'] == 'ja' and float(r['Einkaufsmenge'] or 1e9) <= max(100, 2*float(r['Native_need'])):
            prices[r['MPN']] = (unit, 'DigiKey EUR snapshot 2026-12-16', r['URL'], 'Historical quantity tier; re-quote current pooled quantity')
    for r in csv.DictReader((root/'output/elena_prototyp_v04/Beschaffung_25_MPN.csv').open(encoding='utf-8-sig')):
        try:
            unit = float(r['EUR_Stueck'])
        except (TypeError, ValueError):
            continue
        if unit > 0 and r['MPN'] not in prices:
            prices[r['MPN']] = (unit, 'PROTO04 small-quantity EUR snapshot 2026-12-17', r['Quelle'], 'Small-quantity price retained conservatively; re-quote 25-piece lot')
    anchors = {
        'LTC4296AUK-1#PBF': (16.3276, 'https://www.digikey.de/en/products/detail/analog-devices-inc/LTC4296AUK-1-PBF/18587613'),
        'ADIN2111BCPZ-R7': (12.7864, 'https://www.digikey.be/en/products/detail/analog-devices-inc/ADIN2111BCPZ-R7/15906312'),
        'ADIN1110BCPZ-R7': (8.3032, 'https://www.digikey.de/de/products/detail/analog-devices-inc/ADIN1110BCPZ-R7/14290681'),
        'LM76005RNPR': (3.6708, 'https://www.digikey.de/en/products/detail/texas-instruments/LM76005RNPR/13174053'),
        'SRP1265A-6R8M': (.9976, 'https://www.digikey.de/de/products/detail/bourns-inc/SRP1265A-6R8M/4876631'),
        '04533.15MR': (1.63, 'https://www.mouser.de/en/c/circuit-protection/fuses/surface-mount-fuses/?pg=2&tradename=NANO2'),
        'TSM-109-01-L-DV-P-TR': (2.34, 'https://es.farnell.com/en-ES/samtec/tsm-109-01-l-dv-p-tr/pin-header-18pos-2row-2-54mm-smt/dp/3662964'),
    }
    for mpn, (unit, url) in anchors.items():
        prices[mpn] = (unit, 'Public EUR tier snapshot, OPT05 research 2026-12-17', url, 'EU checkout, shared quantity, overage and allocation require confirmation')
    return prices

def estimate(mpn):
    specials = {
        'CMM-2718AB-38108-TR': (1, 3), 'ICI70CGI-222': (2, 3), 'ICI70CGI-222N': (2, 3.5),
        '6SVP470M': (1.2, 2.5), 'C2220X105K2RACTU': (1.2, 3.5),
        'GRM32ER72A475KE14L': (.4, 1.2), 'C1206C226K8RAC7800': (.15, .55),
        'WSLP2512R0300FEA': (.6, 2), 'WSL2512R0300FEA': (.5, 1.7),
        'TL3342F260QG': (.2, .8), '0532610271': (.3, .9),
        'PESD3V3S1BA,115': (.05, .25), 'ESDLC3V3D3B-TP': (.05, .25),
        'SMBJ30A-13-F': (.1, .4),
    }
    if mpn in specials:
        return specials[mpn]
    if mpn.startswith(('0603W', '0805W', '1210W', 'RC0603', 'RC1206', 'AC0805', 'AC1210', 'RC2512')):
        return .015, .12
    if mpn.startswith(('C0', 'C1', 'C2', 'C3', 'CC0', 'CC1', 'CL21')):
        return .025, .35
    raise ValueError(f'No price or explicit engineering allowance for {mpn}')

def material_prices(root, lab, out):
    prices = load_prices(root)
    result = {}
    for v in ['Z','E','XE','M']:
        source = list(csv.DictReader((lab/'OPT5'/v/'OPT05_Cost_BOM.csv').open(encoding='utf-8-sig')))
        groups = collections.defaultdict(list)
        for r in source:
            groups[r['MPN']].append(r)
        rows = []
        for mpn, refs in sorted(groups.items()):
            if mpn in prices:
                lo, basis, url, note = prices[mpn]
                hi = lo * 1.15
                quality = 'Price snapshot; upper includes 15% price uncertainty'
            else:
                lo, hi = estimate(mpn)
                basis, url, note = 'Explicit engineering allowance, no exact supplier price', '', 'Must obtain exact line quotation'
                quality = 'Estimate'
            n = len(refs)
            rows.append(dict(MPN=mpn, Manufacturer=refs[0]['Manufacturer'], References=','.join(r['Designator'] for r in refs), Per_board=n, Net_need_25=25*n, EUR_unit_low=round(lo,6), EUR_unit_high=round(hi,6), EUR_board_low=round(lo*n,6), EUR_board_high=round(hi*n,6), EUR_lot25_low=round(lo*n*25,4), EUR_lot25_high=round(hi*n*25,4), Price_quality=quality, Basis=basis, Source=url, Caveat=note))
        with (out/(v+'_Materialpreise_25.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        result[v] = dict(low=sum(r['EUR_board_low'] for r in rows), high=sum(r['EUR_board_high'] for r in rows), mpn_groups=len(rows), snapshot_groups=sum(r['Price_quality']!='Estimate' for r in rows), estimated_groups=sum(r['Price_quality']=='Estimate' for r in rows), all_lines_have_nonzero_price_or_named_allowance=True, confirmed_current_supplier_quote=False)
    (out/'Materialpreisabdeckung.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
