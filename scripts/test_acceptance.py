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

# Messages et types de BAL (T4), contrôle 0.7, Q1
K4 = meta['cles']['t4']
c4 = lambda k: K4.index(k)
cou = meta['couloirs']


def t4(fin, typ=None, couloir=None, k='total_bal'):
    return sum(r[c4(k)] or 0 for r in S[fin]['c']
               if (typ is None or r[1] == typ) and (couloir is None or cou[r[0]] == couloir))


em = {t: t4('2026M10', t, k='lignes_emises') for t in ('APP', 'ORG', 'PER')}
tot_em = sum(em.values())
check('Messages émis France T4 2026M10, parts APP/ORG/PER', (72457449, 54.3, 20.2, 25.5),
      (tot_em, pct(em['APP'], tot_em), pct(em['ORG'], tot_em), pct(em['PER'], tot_em)))
ba = {t: t4('2026M10', t, k='bal_actives_plancher') for t in ('APP', 'ORG', 'PER')}
tba = sum(ba.values())
check('BAL émettrices par type T4 2026M10', ((3725, 2.0), (33824, 17.8), (152489, 80.2)),
      tuple((ba[t], pct(ba[t], tba)) for t in ('APP', 'ORG', 'PER')))
dest = {t: t4('2026M10', t, k='bal_inactives_destinataires') for t in ('PER', 'ORG', 'APP')}
check('BAL inactives qui reçoivent, tous types T4 2026M10', (239104, 228740, 9946, 418),
      (sum(dest.values()), dest['PER'], dest['ORG'], dest['APP']))
bio = t4('2026M10', 'APP', 'Biologie médicale', 'lignes_emises')
check('Messages émis APP Biologie médicale 2026M10', (18259649, 25.2, 598),
      (bio, pct(bio, tot_em), t4('2026M10', 'APP', 'Biologie médicale', 'bal_actives_plancher')))
vb = t4('2026M10', 'PER', 'Médecine de ville')
check('Médecine de ville PER, messages par BAL et par mois', (127.4, 16.4),
      (round(t4('2026M10', 'PER', 'Médecine de ville', 'lignes_recues') / vb / 2, 1),
       round(t4('2026M10', 'PER', 'Médecine de ville', 'lignes_emises') / vb / 2, 1)))
K3 = meta['cles']['t3']
q = S['2026M10']['q']
check('Publiées à titulaire non actif T3 2026M10', (36769, 498086, 7.4),
      (q[K3.index('pub_titulaire_non_actif')], q[K3.index('bal_publiees')],
       pct(q[K3.index('pub_titulaire_non_actif')], q[K3.index('bal_publiees')])))
q1 = {m['mois']: m['lignes_emises'] for m in meta['q1_mensuel']}
check('Messages émis France septembre 2026 (Q1)', 37567932, q1['2026M09'])
for t, (n, e, a) in {'ORG': (111286, 33824, 44483), 'APP': (8055, 3725, 3920)}.items():
    b = S['2026M10']['bal'][t]
    check('BAL %s 2026M10 : parc, émettrices, actives' % t, (n, e, pct(e, n), a, pct(a, n)),
          (b[0], t4('2026M10', t, k='bal_actives_plancher'), pct(t4('2026M10', t, k='bal_actives_plancher'), b[0]),
           t4('2026M10', t, k='bal_actives_plafond'), pct(t4('2026M10', t, k='bal_actives_plafond'), b[0])))

# Vue établissement et différence avec l'observatoire (brief du 22/12/2026, § 5)
f3 = lambda k: q[K3.index(k)]
check('Publiées inactives 2026M10', (237465, 498086, 47.7),
      (f3('pub_sans_signe_de_vie'), f3('bal_publiees'), pct(f3('pub_sans_signe_de_vie'), f3('bal_publiees'))))
check('Publiées inactives sans information de connexion', (140356, 59),
      (f3('dont_pub_sans_info_connexion'), round(100 * f3('dont_pub_sans_info_connexion') / f3('pub_sans_signe_de_vie'))))
hop = lambda fin, t, k: t4(fin, t, 'Hôpital', k)
for fin, t, att in [('2026M10', 'PER', (207230, 38600, 18.6, 63741, 30.8)), ('2026M02', 'PER', (195491, 38950, 19.9, 59281, 30.3)),
                    ('2026M10', 'ORG', (63462, 21454, 33.8, 25372, 40.0)), ('2026M10', 'APP', (4377, 2176, 49.7, 2235, 51.1))]:
    n, e, a = (hop(fin, t, k) for k in ('total_bal', 'bal_actives_plancher', 'bal_actives_plafond'))
    check('Hôpital %s %s : parc, émission, activité' % (t, fin), att, (n, e, pct(e, n), a, pct(a, n)))
check('Hôpital, BAL inactives qui reçoivent', (108747, 102273, 6158, 316),
      tuple(hop('2026M10', t, 'bal_inactives_destinataires') for t in (None, 'PER', 'ORG', 'APP')))
et = meta['etablissements']
check('Établissements suivis (EG, EJ)', (4193, 3456, 737), (et['nb'], et['nb_par_type']['EG'], et['nb_par_type']['EJ']))
check('Établissements suivis, somme des régions', et['nb'], sum(et['nb_par_region'].values()))
check('Établissements suivis, Bretagne', 182, et['nb_par_region']['BRE'])
le = et['lecture']
check('Phrase de lecture', (100, 264, 70, 143489), (le['seuil'], le['nb'], round(100 * le['inactives'] / le['total_inactives']), le['total_inactives']))
idx = J('etablissements/index.json')
pont = [v for v in idx.values() if 'PONTCHAILLOU' in v[0]]
check('Index : « pontchaillou »', (2, True), (len(pont), ['CHRU RENNES SITE PONTCHAILLOU', '35', '350000741', 'EG', 'BRE'] in pont))
check('Index : aucun regroupement', 0, sum(k.startswith('REGROUPE-') for k in idx))

ko = 0
for nom, a, o, ok in res:
    print(('OK   ' if ok else 'ÉCHEC'), nom, '' if ok else ': attendu %r, obtenu %r' % (a, o))
    ko += not ok
print('%d/%d contrôles d’acceptation passés' % (len(res) - ko, len(res)))
sys.exit(1 if ko else 0)
