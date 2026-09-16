#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Consolide les livraisons territoriales (T1_1, T1_2, T2_1, T2_2, T3_1..3, T4)
en un jeu de donnees unique pour le tableau de bord."""
import pandas as pd, json, sys
from collections import OrderedDict

SRC = '/mnt/user-data/uploads/'
rd = lambda f: pd.read_csv(SRC + f, sep=';', encoding='utf-8', dtype={'departement': str})
t11, t12, t21, t22 = rd('T1_1.csv'), rd('T1_2.csv'), rd('T2_1.csv'), rd('T2_2.csv')
t31, t32, t33, t4 = rd('T3_1.csv'), rd('T3_2.csv'), rd('T3_3.csv'), rd('T4.csv')

REGIONS = {
 'ARA': 'Auvergne-Rhône-Alpes', 'BFC': 'Bourgogne-Franche-Comté', 'BRE': 'Bretagne',
 'CVL': 'Centre-Val de Loire', 'COR': 'Corse', 'GES': 'Grand Est', 'HDF': 'Hauts-de-France',
 'IDF': 'Île-de-France', 'NOR': 'Normandie', 'NAQ': 'Nouvelle-Aquitaine', 'OCC': 'Occitanie',
 'PDL': 'Pays de la Loire', 'PAC': "Provence-Alpes-Côte d'Azur", 'GUA': 'Guadeloupe',
 'MAR': 'Martinique', 'GUY': 'Guyane', 'REU': 'La Réunion', 'MAY': 'Mayotte', 'COM': 'Collectivités d\'outre-mer'}
DEPTS = {
 '01': ('Ain','ARA'), '02': ('Aisne','HDF'), '03': ('Allier','ARA'), '04': ('Alpes-de-Haute-Provence','PAC'),
 '05': ('Hautes-Alpes','PAC'), '06': ('Alpes-Maritimes','PAC'), '07': ('Ardèche','ARA'), '08': ('Ardennes','GES'),
 '09': ('Ariège','OCC'), '10': ('Aube','GES'), '11': ('Aude','OCC'), '12': ('Aveyron','OCC'),
 '13': ('Bouches-du-Rhône','PAC'), '14': ('Calvados','NOR'), '15': ('Cantal','ARA'), '16': ('Charente','NAQ'),
 '17': ('Charente-Maritime','NAQ'), '18': ('Cher','CVL'), '19': ('Corrèze','NAQ'), '2A': ('Corse-du-Sud','COR'),
 '2B': ('Haute-Corse','COR'), '21': ("Côte-d'Or",'BFC'), '22': ("Côtes-d'Armor",'BRE'), '23': ('Creuse','NAQ'),
 '24': ('Dordogne','NAQ'), '25': ('Doubs','BFC'), '26': ('Drôme','ARA'), '27': ('Eure','NOR'),
 '28': ('Eure-et-Loir','CVL'), '29': ('Finistère','BRE'), '30': ('Gard','OCC'), '31': ('Haute-Garonne','OCC'),
 '32': ('Gers','OCC'), '33': ('Gironde','NAQ'), '34': ('Hérault','OCC'), '35': ('Ille-et-Vilaine','BRE'),
 '36': ('Indre','CVL'), '37': ('Indre-et-Loire','CVL'), '38': ('Isère','ARA'), '39': ('Jura','BFC'),
 '40': ('Landes','NAQ'), '41': ('Loir-et-Cher','CVL'), '42': ('Loire','ARA'), '43': ('Haute-Loire','ARA'),
 '44': ('Loire-Atlantique','PDL'), '45': ('Loiret','CVL'), '46': ('Lot','OCC'), '47': ('Lot-et-Garonne','NAQ'),
 '48': ('Lozère','OCC'), '49': ('Maine-et-Loire','PDL'), '50': ('Manche','NOR'), '51': ('Marne','GES'),
 '52': ('Haute-Marne','GES'), '53': ('Mayenne','PDL'), '54': ('Meurthe-et-Moselle','GES'), '55': ('Meuse','GES'),
 '56': ('Morbihan','BRE'), '57': ('Moselle','GES'), '58': ('Nièvre','BFC'), '59': ('Nord','HDF'),
 '60': ('Oise','HDF'), '61': ('Orne','NOR'), '62': ('Pas-de-Calais','HDF'), '63': ('Puy-de-Dôme','ARA'),
 '64': ('Pyrénées-Atlantiques','NAQ'), '65': ('Hautes-Pyrénées','OCC'), '66': ('Pyrénées-Orientales','OCC'),
 '67': ('Bas-Rhin','GES'), '68': ('Haut-Rhin','GES'), '69': ('Rhône','ARA'), '70': ('Haute-Saône','BFC'),
 '71': ('Saône-et-Loire','BFC'), '72': ('Sarthe','PDL'), '73': ('Savoie','ARA'), '74': ('Haute-Savoie','ARA'),
 '75': ('Paris','IDF'), '76': ('Seine-Maritime','NOR'), '77': ('Seine-et-Marne','IDF'), '78': ('Yvelines','IDF'),
 '79': ('Deux-Sèvres','NAQ'), '80': ('Somme','HDF'), '81': ('Tarn','OCC'), '82': ('Tarn-et-Garonne','OCC'),
 '83': ('Var','PAC'), '84': ('Vaucluse','PAC'), '85': ('Vendée','PDL'), '86': ('Vienne','NAQ'),
 '87': ('Haute-Vienne','NAQ'), '88': ('Vosges','GES'), '89': ('Yonne','BFC'), '90': ('Territoire de Belfort','BFC'),
 '91': ('Essonne','IDF'), '92': ('Hauts-de-Seine','IDF'), '93': ('Seine-Saint-Denis','IDF'), '94': ('Val-de-Marne','IDF'),
 '95': ("Val-d'Oise",'IDF'), '971': ('Guadeloupe','GUA'), '972': ('Martinique','MAR'), '973': ('Guyane','GUY'),
 '974': ('La Réunion','REU'), '976': ('Mayotte','MAY'), '975': ('Saint-Pierre-et-Miquelon','COM'),
 '977': ('Saint-Barthélemy','COM'), '978': ('Saint-Martin','COM'), '986': ('Wallis-et-Futuna','COM'),
 '987': ('Polynésie française','COM'), '988': ('Nouvelle-Calédonie','COM')}
PROFS = ['Médecin', 'Infirmier', 'Pharmacien', 'Chirurgien-Dentiste',
         'Masseur-Kinésithérapeute', 'Sage-Femme']
NUM = ['total_bal_per', 'praticiens_detenteurs', 'bal_actives_plancher',
       'bal_actives_plafond', 'praticiens_emetteurs']

def norm(d):
    if d in ('FLXREF',): return 'FLXREF'
    if d in ('NR', '20', '00') or d not in DEPTS: return 'NR'
    return d
for df in (t11, t21, t31, t4):
    df['dept'] = df.departement.map(norm)

def agg(df, mask):
    s = df[mask][NUM].sum()
    return {k: int(s[k]) for k in NUM}

def bloc_prof(df_num, df_den, sel_dept):
    out = OrderedDict()
    for prof in PROFS + ['Toutes professions']:
        pm = (df_num.profession == prof) if prof != 'Toutes professions' else pd.Series(True, index=df_num.index)
        entry = OrderedDict()
        for mode, mm in (('tous', pd.Series(True, index=df_num.index)),
                         ('liberal', df_num.mode_exercice == 'LIBERAL'),
                         ('salarie', df_num.mode_exercice == 'SALARIE')):
            entry[mode] = agg(df_num, sel_dept & pm & mm)
        if df_den is not None:
            dm = (df_den.profession == prof) if prof != 'Toutes professions' else pd.Series(True, index=df_den.index)
            entry['praticiens_inscrits'] = int(df_den[dm].praticiens_du_territoire.sum())
        out[prof] = entry
    return out

departements = []
for code, (nom, reg) in DEPTS.items():
    sel = t11.dept == code
    den = t21[t21.dept == code]
    q = t31[t31.dept == code]
    qd = {k: int(q[k].sum()) for k in ['total_bal_per', 'bal_info_indisponible', 'bal_absentes_photo',
                                        'bal_publiees', 'pub_sans_signe_de_vie', 'pub_sans_vie_sollicitees',
                                        'praticiens_du_departement']}
    c = t4[t4.dept == code]
    couloirs = [OrderedDict(couloir=r.couloir, type_bal=r.type_bal, total_bal=int(r.total_bal),
                            bal_actives_plancher=int(r.bal_actives_plancher),
                            bal_actives_plafond=int(r.bal_actives_plafond))
                for r in c.groupby(['couloir', 'type_bal'], as_index=False)[['total_bal', 'bal_actives_plancher', 'bal_actives_plafond']].sum().itertuples()]
    departements.append(OrderedDict(code=code, nom=nom, region=reg,
                                    professions=bloc_prof(t11, den, sel), qualite=qd, couloirs=couloirs))

# Blocs non territorialises
def bloc_hors(code):
    sel = t11.dept == code
    q = t31[t31.dept == code]
    return OrderedDict(professions=bloc_prof(t11, None, sel),
                       qualite={k: int(q[k].sum()) for k in ['total_bal_per', 'bal_info_indisponible',
                                                              'bal_absentes_photo', 'bal_publiees', 'pub_sans_signe_de_vie']},
                       praticiens_inscrits_NR=int(t21[t21.dept == 'NR'].praticiens_du_territoire.sum()) if code == 'NR' else None)

# National : complet (T1_2, inclut les non territorialises) et territorialise (somme des departements)
def nat_complet():
    out = OrderedDict()
    for prof in PROFS + ['Toutes professions']:
        pm = (t12.profession == prof) if prof != 'Toutes professions' else pd.Series(True, index=t12.index)
        e = OrderedDict()
        for mode, mm in (('tous', pd.Series(True, index=t12.index)), ('liberal', t12.mode_exercice == 'LIBERAL'), ('salarie', t12.mode_exercice == 'SALARIE')):
            e[mode] = agg(t12, pm & mm)
        dm = (t21.profession == prof) if prof != 'Toutes professions' else pd.Series(True, index=t21.index)
        e['praticiens_inscrits'] = int(t21[dm].praticiens_du_territoire.sum())
        out[prof] = e
    return out
sel_terr = t11.dept.isin(DEPTS.keys())
den_terr = t21[t21.dept.isin(DEPTS.keys())]

data = OrderedDict(
    meta=OrderedDict(
        source='BICOEUR (ANS), extraction territoriale executee le 15 septembre 2026 par R. Levasseur',
        image_annuaire='2026M03', fenetre_emission='2026-02-01 au 2026-03-31 (59 jours, periodes 2026M02 et 2026M03)',
        photo_connexions='2026M03, arretee au 31 mars 2026',
        definitions=OrderedDict(
            bal_actives_plancher='BAL personnelle ayant emis au moins un message sur la fenetre',
            bal_actives_plafond='BAL ayant emis OU dont la derniere connexion est posterieure au 1er fevrier 2026 (releves automatiques comprises), hors sentinelle 1900',
            praticiens_emetteurs='professionnels distincts ayant emis depuis au moins une de leurs BAL',
            praticiens_inscrits='professionnels actifs et autorises a exercer, inscrits au RPPS, par departement d inscription (tous modes d exercice)',
            mode_exercice='liberal si au moins une activite liberale, salarie sinon (definition ANS)',
            pub_sans_signe_de_vie='adresse publiee a l annuaire sans emission ni connexion depuis le 1er fevrier, photo disponible et sans sentinelle',
            bal_info_indisponible='BAL dont la photo Connexions porte la sentinelle 1900-01-01 (qualite de remontee, pas inactivite)'),
        limites=[
            'ANOMALIE 1 : 174 042 BAL (22 % du parc, 129 128 praticiens) sont codees FLXREF au lieu de leur departement, par erreur dans la branche professionnel de la cascade (idfluxmaj_dept au lieu de cddept_dept). Elles sont isolees dans non_territorialise.FLXREF et absentes des departements. Correction demandee, un mot a changer.',
            'ANOMALIE 2 : le denominateur T2 n est pas ventile par mode d exercice (MIN hors GROUP BY). praticiens_inscrits est donc tous modes confondus ; la penetration par mode n est pas calculable.',
            'Le numerateur territorialise les BAL par departement de la structure (puis du professionnel), le denominateur par departement d inscription du professionnel : deux geographies proches mais differentes, d ou de rares equipements superieurs a 100 %.',
            'praticiens_inscrits (364 487 medecins) est plus large que les medecins en activite DREES (237 200) : il inclut tous les inscrits actifs autorises. Les penetrations sont donc calculees sur une base plus large que le potentiel DREES utilise au national.',
            'Fenetre de 59 jours : taux mecaniquement superieurs a ceux de la fenetre nationale de 28 jours ; ne pas comparer directement.',
            'Multi-site : un professionnel peut compter dans plusieurs departements. Somme des departements = 640 902 praticiens, total dedoublonne = 612 473.']),
    national_complet=nat_complet(),
    national_territorialise=bloc_prof(t11, den_terr, sel_terr),
    praticiens_national_dedoublonne=int(t33.iloc[0, 0]),
    praticiens_inscrits_national_total=int(t22.iloc[0, 0]),
    origine_rattachement=[OrderedDict(origine=r.origine_rattachement, nb_bal=int(r.nb_bal), nb_praticiens=int(r.nb_praticiens)) for r in t32.itertuples()],
    regions=REGIONS,
    departements=departements,
    non_territorialise=OrderedDict(FLXREF=bloc_hors('FLXREF'), NR=bloc_hors('NR')))

out = '/mnt/user-data/outputs/dashboard_data.json'
with open(out, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=1)

# Controles
tot = sum(d['professions']['Toutes professions']['tous']['total_bal_per'] for d in departements)
flx = data['non_territorialise']['FLXREF']['professions']['Toutes professions']['tous']['total_bal_per']
nr = data['non_territorialise']['NR']['professions']['Toutes professions']['tous']['total_bal_per']
print('departements:', len(departements), '| BAL territorialisees:', tot, '| FLXREF:', flx, '| NR:', nr, '| somme:', tot + flx + nr)
print('taille json:', round(len(json.dumps(data, ensure_ascii=False)) / 1024), 'Ko')
m = data['national_territorialise']['Médecin']
print('Medecins territorialises tous modes:', m['tous'], '| inscrits:', m['praticiens_inscrits'])
