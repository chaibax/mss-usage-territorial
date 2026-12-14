#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Contrôles d'acceptation de la livraison n°4 (brief § 5), vérifiés sur les JSON produits.

    python scripts/test_acceptance.py site/data

Ces valeurs ne servent qu'à tester cette livraison : elles ne sont jamais lues par le site.
"""
import json
import os
import sys

D = sys.argv[1] if len(sys.argv) > 1 else 'site/data'
J = lambda n: json.load(open(os.path.join(D, n), encoding='utf-8'))
meta, fr, regs, deps, top = J('meta.json'), J('france.json'), J('regions.json'), J('departements.json'), J('top10.json')
K1 = meta['cles']['t1']
KI = meta['cles']['t1i']
KE1 = meta['cles']['e1']
KE3 = meta['cles']['e3']
v1 = lambda arr, k: arr[K1.index(k)]
pct = lambda a, b: round(100 * a / b, 1)
res = []


def check(nom, attendu, obtenu):
    res.append((nom, attendu, obtenu, attendu == obtenu))


S = fr['s']
tp = lambda f: S[f]['p']['Toutes professions']['tous']
check('BAL personnelles 2026M03', 790027, v1(tp('2026M03'), 'total_bal_per'))
check('BAL personnelles 2026M10', 813273, v1(tp('2026M10'), 'total_bal_per'))
check('Taux émission PER 2026M02', 17.7, pct(v1(tp('2026M02'), 'bal_actives_plancher'), v1(tp('2026M02'), 'total_bal_per')))
check('Taux émission PER 2026M10', (18.8, 152489, 813273), (pct(v1(tp('2026M10'), 'bal_actives_plancher'), v1(tp('2026M10'), 'total_bal_per')), v1(tp('2026M10'), 'bal_actives_plancher'), v1(tp('2026M10'), 'total_bal_per')))
check('Taux activité PER 2026M02', 35.1, pct(v1(tp('2026M02'), 'bal_actives_plafond'), v1(tp('2026M02'), 'total_bal_per')))
check('Taux activité PER 2026M10', (35.8, 290982), (pct(v1(tp('2026M10'), 'bal_actives_plafond'), v1(tp('2026M10'), 'total_bal_per')), v1(tp('2026M10'), 'bal_actives_plafond')))
t5 = S['2026M10']['t5']
check('Praticiens émetteurs T5 2026M10', (129415, 631380), (t5[1], t5[0]))
ml = S['2026M10']['p']['Médecin']['liberal']
check('Médecins libéraux émetteurs T1N 2026M10', (56265, 118979, 47.3), (v1(ml, 'praticiens_emetteurs'), v1(ml, 'praticiens_detenteurs'), pct(v1(ml, 'praticiens_emetteurs'), v1(ml, 'praticiens_detenteurs'))))
nr = S['2026M10']['q3']['PER']['aucun']
check('BAL PER non rattachées 2026M10', (36084, 4.4), (nr, pct(nr, 813273)))
check('Publiées sans signe de vie sollicitées T3 2026M10', 180912, S['2026M10']['q'][meta['cles']['t3'].index('pub_sans_vie_sollicitees')])
check('BAL PER couloir Hôpital (E1 = T4) 2026M10', 207230, next(c for c in meta['controles'] if c['controle'].startswith('E1 PER'))['obtenu'])
check('Liste de référence objectif (E3)', 183721, fr['e3'][meta['point_zero']]['tous'][KE3.index('nb_reference')])
d74 = next(d for d in deps if d['code'] == '74')['s']['2026M10']['p']['Médecin']['ins']['tous']
check('Médecins 74 couverture', (1863, 703, 2729, 68.3, 25.8), (d74[KI.index('praticiens_detenteurs')], d74[KI.index('praticiens_emetteurs')], d74[-1], pct(d74[1], d74[-1]), pct(d74[2], d74[-1])))
ara = next(r for r in regs if r['code'] == 'ARA')['s']['2026M10']['p']['Médecin']['tous']
check('Médecins ARA émetteurs parmi titulaires (T1)', (13066, 33360, 39.2), (v1(ara, 'praticiens_emetteurs'), v1(ara, 'praticiens_detenteurs'), pct(v1(ara, 'praticiens_emetteurs'), v1(ara, 'praticiens_detenteurs'))))
check('Établissements opérateur muet / partiel', (44, 5), (meta['operateurs']['nb_etab_muets'], meta['operateurs']['nb_etab_partiels']))
b = top['regions']['BRE']['annuaire'][0]
check('Bretagne 1er top annuaire', (True, '22', 953), ('YVES LE FOLL' in b['nom'].upper(), b['dept'], b['inactives_sollicitees']))
b = top['regions']['IDF']['annuaire'][0]
check('IDF 1er top annuaire', (True, '75', 1404), ('PITIE' in b['nom'].upper().replace('É', 'E'), b['dept'], b['inactives_sollicitees']))
b = top['regions']['BRE']['usage'][0]
check('Bretagne 1er top usage', (True, '29', 633, 636, 99.5), ('BREST' in b['nom'].upper(), b['dept'], b['inactives_per'], b['bal_per'], round(100 * b['score'], 1)))
rups = sorted((r['operateur'], r['mois']) for r in meta['ruptures'] if r['annotee'])
check('Ruptures annotées', [('proxysmtp.mssante.fr', '2026M03'), ('smtpmssv2.sante-ra.fr', '2026M05')], rups)

ko = 0
for nom, a, o, ok in res:
    print(('OK   ' if ok else 'ÉCHEC'), nom, '' if ok else ': attendu %r, obtenu %r' % (a, o))
    ko += not ok
print('%d/%d contrôles d’acceptation passés' % (len(res) - ko, len(res)))
sys.exit(1 if ko else 0)
