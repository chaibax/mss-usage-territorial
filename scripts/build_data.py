#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Construit les JSON du tableau de bord « Usage réel MSSanté par territoire »
à partir d'une livraison BICOEUR (ANS) en CSV.

    python scripts/build_data.py --csv-dir <dossier> --out site/data [--config config.json]
                                 [--bio-csv <synthese_mensuelle_nationale_AAAA-MM.csv>]

Le script lit les CSV, contrôle la cohérence des volumes, agrège et écrit :
    meta.json, france.json, regions.json, departements.json, top10.json,
    etablissements/<REGION>.json
et, si --bio-csv est fourni, biologie.json (page de travail #/travail/biologie).
Il s'arrête avec un code de sortie non nul si un fichier obligatoire manque
ou si un contrôle de cohérence ne passe pas.
"""
import argparse
import glob
import json
import math
import os
import re
import sys
from collections import OrderedDict, defaultdict

import pandas as pd

# ---------------------------------------------------------------------------
# Référentiels
# ---------------------------------------------------------------------------
REGIONS = OrderedDict([
    ('ARA', 'Auvergne-Rhône-Alpes'), ('BFC', 'Bourgogne-Franche-Comté'), ('BRE', 'Bretagne'),
    ('CVL', 'Centre-Val de Loire'), ('COR', 'Corse'), ('GES', 'Grand Est'), ('HDF', 'Hauts-de-France'),
    ('IDF', 'Île-de-France'), ('NOR', 'Normandie'), ('NAQ', 'Nouvelle-Aquitaine'), ('OCC', 'Occitanie'),
    ('PDL', 'Pays de la Loire'), ('PAC', "Provence-Alpes-Côte d'Azur"), ('GUA', 'Guadeloupe'),
    ('MAR', 'Martinique'), ('GUY', 'Guyane'), ('REU', 'La Réunion'), ('MAY', 'Mayotte'),
    ('COM', 'Autres collectivités')])
DEPTS = OrderedDict([
    ('01', ('Ain', 'ARA')), ('02', ('Aisne', 'HDF')), ('03', ('Allier', 'ARA')), ('04', ('Alpes-de-Haute-Provence', 'PAC')),
    ('05', ('Hautes-Alpes', 'PAC')), ('06', ('Alpes-Maritimes', 'PAC')), ('07', ('Ardèche', 'ARA')), ('08', ('Ardennes', 'GES')),
    ('09', ('Ariège', 'OCC')), ('10', ('Aube', 'GES')), ('11', ('Aude', 'OCC')), ('12', ('Aveyron', 'OCC')),
    ('13', ('Bouches-du-Rhône', 'PAC')), ('14', ('Calvados', 'NOR')), ('15', ('Cantal', 'ARA')), ('16', ('Charente', 'NAQ')),
    ('17', ('Charente-Maritime', 'NAQ')), ('18', ('Cher', 'CVL')), ('19', ('Corrèze', 'NAQ')), ('2A', ('Corse-du-Sud', 'COR')),
    ('2B', ('Haute-Corse', 'COR')), ('21', ("Côte-d'Or", 'BFC')), ('22', ("Côtes-d'Armor", 'BRE')), ('23', ('Creuse', 'NAQ')),
    ('24', ('Dordogne', 'NAQ')), ('25', ('Doubs', 'BFC')), ('26', ('Drôme', 'ARA')), ('27', ('Eure', 'NOR')),
    ('28', ('Eure-et-Loir', 'CVL')), ('29', ('Finistère', 'BRE')), ('30', ('Gard', 'OCC')), ('31', ('Haute-Garonne', 'OCC')),
    ('32', ('Gers', 'OCC')), ('33', ('Gironde', 'NAQ')), ('34', ('Hérault', 'OCC')), ('35', ('Ille-et-Vilaine', 'BRE')),
    ('36', ('Indre', 'CVL')), ('37', ('Indre-et-Loire', 'CVL')), ('38', ('Isère', 'ARA')), ('39', ('Jura', 'BFC')),
    ('40', ('Landes', 'NAQ')), ('41', ('Loir-et-Cher', 'CVL')), ('42', ('Loire', 'ARA')), ('43', ('Haute-Loire', 'ARA')),
    ('44', ('Loire-Atlantique', 'PDL')), ('45', ('Loiret', 'CVL')), ('46', ('Lot', 'OCC')), ('47', ('Lot-et-Garonne', 'NAQ')),
    ('48', ('Lozère', 'OCC')), ('49', ('Maine-et-Loire', 'PDL')), ('50', ('Manche', 'NOR')), ('51', ('Marne', 'GES')),
    ('52', ('Haute-Marne', 'GES')), ('53', ('Mayenne', 'PDL')), ('54', ('Meurthe-et-Moselle', 'GES')), ('55', ('Meuse', 'GES')),
    ('56', ('Morbihan', 'BRE')), ('57', ('Moselle', 'GES')), ('58', ('Nièvre', 'BFC')), ('59', ('Nord', 'HDF')),
    ('60', ('Oise', 'HDF')), ('61', ('Orne', 'NOR')), ('62', ('Pas-de-Calais', 'HDF')), ('63', ('Puy-de-Dôme', 'ARA')),
    ('64', ('Pyrénées-Atlantiques', 'NAQ')), ('65', ('Hautes-Pyrénées', 'OCC')), ('66', ('Pyrénées-Orientales', 'OCC')),
    ('67', ('Bas-Rhin', 'GES')), ('68', ('Haut-Rhin', 'GES')), ('69', ('Rhône', 'ARA')), ('70', ('Haute-Saône', 'BFC')),
    ('71', ('Saône-et-Loire', 'BFC')), ('72', ('Sarthe', 'PDL')), ('73', ('Savoie', 'ARA')), ('74', ('Haute-Savoie', 'ARA')),
    ('75', ('Paris', 'IDF')), ('76', ('Seine-Maritime', 'NOR')), ('77', ('Seine-et-Marne', 'IDF')), ('78', ('Yvelines', 'IDF')),
    ('79', ('Deux-Sèvres', 'NAQ')), ('80', ('Somme', 'HDF')), ('81', ('Tarn', 'OCC')), ('82', ('Tarn-et-Garonne', 'OCC')),
    ('83', ('Var', 'PAC')), ('84', ('Vaucluse', 'PAC')), ('85', ('Vendée', 'PDL')), ('86', ('Vienne', 'NAQ')),
    ('87', ('Haute-Vienne', 'NAQ')), ('88', ('Vosges', 'GES')), ('89', ('Yonne', 'BFC')), ('90', ('Territoire de Belfort', 'BFC')),
    ('91', ('Essonne', 'IDF')), ('92', ('Hauts-de-Seine', 'IDF')), ('93', ('Seine-Saint-Denis', 'IDF')), ('94', ('Val-de-Marne', 'IDF')),
    ('95', ("Val-d'Oise", 'IDF')), ('971', ('Guadeloupe', 'GUA')), ('972', ('Martinique', 'MAR')), ('973', ('Guyane', 'GUY')),
    ('974', ('La Réunion', 'REU')), ('976', ('Mayotte', 'MAY')),
    # Hors région : « Autres collectivités »
    ('20', ('Corse (ancien code 20)', 'COM')), ('975', ('Saint-Pierre-et-Miquelon', 'COM')),
    ('977', ('Saint-Barthélemy', 'COM')), ('978', ('Saint-Martin', 'COM')), ('985', ('Code 985', 'COM')),
    ('986', ('Wallis-et-Futuna', 'COM')), ('987', ('Polynésie française', 'COM')), ('988', ('Nouvelle-Calédonie', 'COM'))])

PROFS = ['Médecin', 'Infirmier', 'Pharmacien', 'Chirurgien-Dentiste', 'Masseur-Kinésithérapeute', 'Sage-Femme']
PROF_ALL = PROFS + ['Toutes professions']
# Professions dont le département d'inscription est renseigné : taux de couverture calculables
PROFS_COUVERTURE = ['Médecin', 'Chirurgien-Dentiste', 'Masseur-Kinésithérapeute']
MODES = OrderedDict([('tous', None), ('liberal', 'LIBERAL'), ('salarie', 'SALARIE')])

K_T1 = ['total_bal_per', 'praticiens_detenteurs', 'bal_actives_plancher', 'bal_actives_plafond',
        'praticiens_emetteurs', 'praticiens_actifs_plafond']
K_T1I = ['total_bal_per', 'praticiens_detenteurs', 'praticiens_emetteurs', 'praticiens_actifs_plafond']
K_T3 = ['total_bal_per', 'bal_info_indisponible', 'bal_absentes_photo', 'bal_publiees', 'pub_sans_signe_de_vie',
        'pub_sans_vie_sollicitees', 'dont_pub_sans_info_connexion', 'bal_titulaire_non_actif',
        'pub_titulaire_non_actif', 'praticiens_du_departement']
K_T4 = ['total_bal', 'bal_actives_plancher', 'bal_actives_plafond', 'bal_inactives', 'dont_sans_info_connexion',
        'bal_inactives_destinataires', 'lignes_emises', 'lignes_recues']
K_E1 = ['nb_bal', 'nb_publiees', 'nb_emettrices', 'nb_actives', 'nb_inactives', 'dont_inactives_sans_info_cx',
        'nb_inactives_publiees', 'nb_inactives_destinataires', 'lignes_recues_par_inactives',
        'nb_sans_info_connexion', 'nb_titulaire_non_actif']
K_E2 = ['nb_bal', 'nb_actives', 'nb_inactives', 'nb_inactives_publiees', 'nb_inactives_destinataires',
        'nb_entrees', 'nb_sorties', 'nb_sorties_inactives']
K_E3 = ['nb_reference', 'dont_ref_sans_info_cx', 'nb_supprimees', 'nb_redevenues_actives',
        'nb_toujours_inactives', 'dont_inactives_liste_rouge']
TYPES = ['PER', 'ORG', 'APP']

MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']
MOIS_LONG = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
             'novembre', 'décembre']
TEXT_COLS = {'departement': str, 'dept_inscription': str, 'cle_structure': str, 'id_national': str}

OBLIGATOIRES = ['T1', 'T1N', 'T1I', 'T2', 'T3', 'T4', 'T5', 'E1', 'E2', 'E3', 'Q1', 'Q3', 'Q4']
FACULTATIFS = ['Q2', 'E4', 'D']


DEFINITIONS = OrderedDict([
    ('BAL active', 'A envoyé au moins un message sur la fenêtre de deux mois, ou s’est connectée depuis le début de la fenêtre. Une BAL dont l’opérateur ne transmet pas la date de connexion et qui n’a rien envoyé est comptée inactive, même si elle est peut-être consultée.'),
    ('Taux d’émission (plancher)', 'Part des BAL qui ont envoyé au moins un message. C’est l’indicateur de tendance : il est mesuré de la même façon chez tous les opérateurs qui remontent leurs échanges.'),
    ('Taux d’activité (plafond)', 'Part des BAL actives au sens ci-dessus. C’est l’indicateur de niveau. Il dépend de la transmission des connexions par l’opérateur.'),
    ('Adresse publiée sans signe de vie', 'BAL publiée dans l’annuaire (hors liste rouge) et inactive.'),
    ('Sollicitée', 'A reçu au moins un message sur la fenêtre, hors expéditeur usager@patient.mssante.fr. Disponible à partir de la fenêtre 2026M10 (sept.-oct. 2026).'),
    ('Sans information de connexion', 'L’opérateur n’a transmis que la valeur par défaut, ou la BAL est absente du relevé des connexions.'),
    ('Liste de référence de l’objectif régional', 'BAL du couloir Hôpital inactives au point zéro (sept.-oct. 2026). Une BAL sort de la liste si elle est supprimée ou redevient active.'),
    ('Taux de couverture', 'Titulaires d’une BAL, ou émetteurs, rapportés aux praticiens du territoire, par département d’inscription. Calculé pour les médecins, les chirurgiens-dentistes et les masseurs-kinésithérapeutes seulement : pour les autres professions, le département d’inscription n’est pas renseigné.'),
    ('Message', 'Une ligne d’échange de BICOEUR (lignes émises, lignes reçues). Les messages émis sont rattachés au département et au couloir de la structure de la BAL qui envoie ; les messages reçus, à ceux de la BAL qui reçoit.'),
    ('BAL personnelle', 'Boîte nominative d’un professionnel de santé, titulaire au RPPS.'),
    ('BAL organisationnelle', 'Boîte d’un service ou d’une structure (secrétariat, pôle, service), sans titulaire.'),
    ('BAL applicative', 'Boîte utilisée par un logiciel (laboratoire, dossier patient hospitalier, radiologie) pour envoyer des documents automatiquement.'),
    ('Titulaire non actif', 'Le professionnel titulaire de la BAL n’a plus d’activité au RPPS à la date de l’extraction.'),
    ('Fenêtre', 'Deux mois glissants : la fenêtre 2026M10 couvre septembre et octobre 2026. Les fenêtres se chevauchent : elles ne s’additionnent jamais.')])
LIMITES = [
    'Une BAL sans information de connexion et sans envoi est comptée inactive, même si elle est peut-être consultée : le taux d’activité dépend de la transmission des connexions par l’opérateur.',
    'Certains mois ont des remontées partielles de la part de certains opérateurs : elles sont recensées sur la page Méthode et limites.',
    'Le statut du titulaire, le mode d’exercice et le couloir sont lus à la date de l’extraction et appliqués à toutes les fenêtres.',
    'Le détail par établissement couvre le seul couloir Hôpital ; le rattachement se fait tantôt au site (établissement géographique), tantôt à l’entité juridique.',
    'Un praticien qui exerce dans plusieurs départements est compté dans chacun. Pour un territoire, additionner les modes d’exercice peut compter deux fois un praticien qui exerce en libéral et en salarié ; pour la France, les praticiens sont dédoublonnés.',
    'Un message correspond à une ligne d’échange de BICOEUR ; un même document envoyé à plusieurs destinataires peut compter plusieurs fois.']


# ---------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------
def trouver(csv_dir, nom):
    motif = re.compile(r'(^|[-_])' + re.escape(nom) + r'\.csv$', re.IGNORECASE)
    trouves = [p for p in glob.glob(os.path.join(csv_dir, '*')) if motif.search(os.path.basename(p))]
    if len(trouves) > 1:
        sys.exit('Plusieurs fichiers correspondent à %s.csv : %s' % (nom, ', '.join(sorted(trouves))))
    return trouves[0] if trouves else None


def lire(path):
    if path is None or os.path.getsize(path) == 0:
        return pd.DataFrame()
    return pd.read_csv(path, sep=';', encoding='utf-8', na_values=['NULL'], keep_default_na=False, dtype=TEXT_COLS)


def lire_controle(csv_dir):
    trouves = [p for p in glob.glob(os.path.join(csv_dir, '*'))
               if re.search(r'controle[ _]de[ _]volumes', os.path.basename(p), re.IGNORECASE)
               and p.lower().endswith(('.xlsx', '.xls'))]
    if not trouves:
        sys.exit('Fichier manquant : contrôle de volume (Excel dont le nom contient « Controle_de_volumes »).')
    return pd.read_excel(sorted(trouves)[-1])


def libelle_fenetre(fin):
    an, m = int(fin[:4]), int(fin[5:])
    m0, a0 = (m - 1, an) if m > 1 else (12, an - 1)
    if a0 == an:
        return '%s-%s %d' % (MOIS[m0 - 1], MOIS[m - 1], an)
    return '%s %d-%s %d' % (MOIS[m0 - 1], a0, MOIS[m - 1], an)


def mois_suivant(per):
    an, m = int(per[:4]), int(per[5:])
    return '%dM%02d' % ((an + 1, 1) if m == 12 else (an, m + 1))


def mois_precedent(per):
    an, m = int(per[:4]), int(per[5:])
    return '%dM%02d' % ((an - 1, 12) if m == 1 else (an, m - 1))


def libelle_mois(per):
    return '%s %s' % (MOIS_LONG[int(per[5:]) - 1], per[:4])


def i(v):
    """Entier JSON, None pour une valeur manquante."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    return int(v)


def somme(df, cols):
    s = df[cols].sum(min_count=1) if len(df) else pd.Series({c: None for c in cols})
    return [i(s[c]) if c in s else None for c in cols]


def add(a, b):
    """Somme élément par élément de deux listes, None neutre."""
    if a is None:
        return list(b)
    return [(x if y is None else (y if x is None else x + y)) for x, y in zip(a, b)]


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--csv-dir', required=True)
    ap.add_argument('--out', default='site/data')
    ap.add_argument('--bio-csv', default=None,
                    help='synthèse mensuelle nationale de la biologie (dossiers facturés, DMP) ; sans elle, biologie.json n’est pas écrit')
    ap.add_argument('--config', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'config.json'))
    args = ap.parse_args()
    cfg = json.load(open(args.config, encoding='utf-8'))
    seuil = cfg.get('seuil_masquage', 10)

    chemins = {n: trouver(args.csv_dir, n) for n in OBLIGATOIRES + FACULTATIFS}
    manquants = [n for n in OBLIGATOIRES if chemins[n] is None]
    if manquants:
        sys.exit('Fichier(s) obligatoire(s) manquant(s) dans %s : %s' % (args.csv_dir, ', '.join(n + '.csv' for n in manquants)))
    D = {n: lire(chemins[n]) for n in OBLIGATOIRES + FACULTATIFS}
    CTRL = lire_controle(args.csv_dir)
    T1, T1N, T1I, T2, T3, T4, T5 = (D[k] for k in ['T1', 'T1N', 'T1I', 'T2', 'T3', 'T4', 'T5'])
    E1, E2, E3, Q1, Q3, Q4 = (D[k] for k in ['E1', 'E2', 'E3', 'Q1', 'Q3', 'Q4'])

    fins = sorted(T1.fin.unique())
    premiere, derniere = fins[0], fins[-1]
    fins_e1 = sorted(E1.fin.unique())
    fin_e1 = fins_e1[-1]
    fins_e2 = sorted(E2.fin.unique())
    fins_e3 = sorted(E3.fin.unique())
    point_zero = fins_e3[0]

    # ------------------------------------------------------------------ contrôles
    erreurs = []
    resultats = []

    def ctrl(nom, attendu, obtenu, fin=None):
        ok = attendu == obtenu
        resultats.append(OrderedDict(controle=nom, fenetre=fin, attendu=attendu, obtenu=obtenu, ok=ok))
        if not ok:
            erreurs.append('%s%s : attendu %s, obtenu %s' % (nom, ' (' + fin + ')' if fin else '', attendu, obtenu))

    def tot(df, col, fin, **filtres):
        sel = df[df.fin == fin]
        for k, v in filtres.items():
            sel = sel[sel[k] == v]
        return int(sel[col].sum())

    for fin in fins:
        ref = tot(CTRL, 'nb_bal', fin, type_bal='PER')
        ctrl('BAL personnelles T1 = contrôle 0.7', ref, tot(T1, 'total_bal_per', fin), fin)
        ctrl('BAL personnelles T1N = contrôle 0.7', ref, tot(T1N, 'total_bal_per', fin), fin)
        ctrl('BAL personnelles T1I = contrôle 0.7', ref, tot(T1I, 'total_bal_per', fin), fin)
        ctrl('BAL personnelles T3 = contrôle 0.7', ref, tot(T3, 'total_bal_per', fin), fin)
        ctrl('BAL personnelles T4 (PER) = contrôle 0.7', ref, tot(T4, 'total_bal', fin, type_bal='PER'), fin)
        ctrl('BAL personnelles Q3 = contrôle 0.7', ref, tot(Q3, 'nb_bal', fin, type_bal='PER'), fin)
        ctrl('BAL personnelles Q4 = contrôle 0.7', ref, tot(Q4, 'nb_bal', fin, type_bal='PER'), fin)
        ctrl('Toutes BAL T4 = contrôle 0.7', tot(CTRL, 'nb_bal', fin), tot(T4, 'total_bal', fin), fin)
        ctrl('BAL actives (plafond) T1 = nb_actives PER contrôle 0.7', tot(CTRL, 'nb_actives', fin, type_bal='PER'),
             tot(T1, 'bal_actives_plafond', fin), fin)
    for fin in fins_e1:
        for t in TYPES:
            ctrl('E1 %s = T4 couloir Hôpital %s' % (t, t),
                 tot(T4[T4.couloir == 'Hôpital'], 'total_bal', fin, type_bal=t), tot(E1, 'nb_bal', fin, type_bal=t), fin)
    e1z = E1[E1.fin == point_zero].groupby(['cle_structure', 'type_bal']).nb_inactives.sum()
    e3z = E3[E3.fin == point_zero].groupby(['cle_structure', 'type_bal']).nb_reference.sum()
    joint = pd.concat([e1z.rename('e1'), e3z.rename('e3')], axis=1).fillna(0)
    ecarts = joint[joint.e1 != joint.e3]
    ctrl('E3 nb_reference = E1 nb_inactives, par établissement et type, au point zéro', 0, int(len(ecarts)), point_zero)

    if erreurs:
        print('CONTRÔLES EN ÉCHEC :', file=sys.stderr)
        for e in erreurs:
            print('  - ' + e, file=sys.stderr)
        sys.exit(2)
    print('%d contrôles passés.' % len(resultats))

    # ------------------------------------------------------------------ qualité de la mesure (Q1)
    noms_op = cfg.get('noms_operateurs', {})
    nom_op = lambda op: ('%s (%s)' % (noms_op[op], op)) if op in noms_op else op
    q = Q1.copy()
    q['em'] = q.emetteurs.fillna(0)
    mois_q1 = sorted(q.periode.unique())
    piv = q.pivot_table(index='operateur', columns='periode', values='em', aggfunc='sum').reindex(columns=mois_q1).fillna(0)
    mediane = piv.median(axis=1)
    dernier_mois = mois_q1[-1]
    parc = q[q.periode == dernier_mois].groupby('operateur').bal_parc.sum()
    poids = parc / parc.sum()
    ruptures = []
    fenetres_set = set(fins)
    for op in piv.index:
        if mediane[op] < cfg['rupture_mediane_min_emetteurs']:
            continue
        for m in mois_q1:
            if piv.loc[op, m] < cfg['rupture_seuil_part_mediane'] * mediane[op]:
                touchees = [f for f in (m, mois_suivant(m)) if f in fenetres_set]
                p = float(poids.get(op, 0) or 0)
                ruptures.append(OrderedDict(
                    operateur=op, nom=nom_op(op), mois=m, libelle_mois=libelle_mois(m), emetteurs=int(piv.loc[op, m]),
                    mediane=float(mediane[op]), poids_parc=round(p, 4), fenetres=touchees,
                    annotee=p >= cfg['rupture_poids_min_annotation']))
    annotations = []
    for r in ruptures:
        if not r['annotee']:
            continue
        for f in r['fenetres']:
            annotations.append(OrderedDict(fin=f, type='rupture', operateur=r['nom'], mois=r['mois'],
                                           texte='Remontée partielle de %s en %s : la baisse de cette fenêtre ne reflète pas l’usage.'
                                                 % (r['nom'], r['libelle_mois'])))
    for f, lab in cfg.get('fenetres_estivales', {}).items():
        if f in fenetres_set:
            annotations.append(OrderedDict(fin=f, type='estival', texte='Fenêtre %s : la baisse saisonnière ne reflète pas une désaffection.' % lab))

    # Volume mensuel national de messages émis (seule série mensuelle du site), valeur manquante comptée 0
    q1_mensuel = [OrderedDict(mois=m, label=libelle_mois(m), lignes_emises=int(q[q.periode == m].lignes_emises.fillna(0).sum()),
                              emetteurs=int(q[q.periode == m].em.sum())) for m in mois_q1]

    # Opérateurs muets ou partiels sur la fenêtre point zéro (mois m-1 et m de la photo E1)
    m_pz = [mois_precedent(fin_e1), fin_e1]
    signe = lambda r: (r.emetteurs if pd.notna(r.emetteurs) else 0) > 0 or (r.bal_photo if pd.notna(r.bal_photo) else 0) > 0
    statut_op = {}
    ops_parc = set(q[(q.periode.isin(m_pz)) & (q.bal_parc.fillna(0) > 0)].operateur)
    for op in sorted(ops_parc):
        vie = []
        for m in m_pz:
            rows = q[(q.operateur == op) & (q.periode == m)]
            vie.append(any(signe(r) for r in rows.itertuples()))
        if not any(vie):
            statut_op[op] = 'muet'
        elif not all(vie):
            statut_op[op] = 'partiel'
    muets = [OrderedDict(operateur=op, bal_parc=i(parc.get(op))) for op, s in statut_op.items() if s == 'muet']
    partiels = [OrderedDict(operateur=op, bal_parc=i(parc.get(op))) for op, s in statut_op.items() if s == 'partiel']

    # ------------------------------------------------------------------ blocs territoriaux
    t2 = T2.copy()
    t2['departement'] = t2.departement.astype(str)

    def bloc_prof(df_t1, df_t1i, df_t2):
        out = OrderedDict()
        for prof in PROF_ALL:
            a = df_t1 if prof == 'Toutes professions' else df_t1[df_t1.profession == prof]
            b = df_t1i if prof == 'Toutes professions' else df_t1i[df_t1i.profession == prof]
            e = OrderedDict()
            for mk, mv in MODES.items():
                aa = a if mv is None else a[a.mode_exercice == mv]
                e[mk] = [int(x or 0) for x in somme(aa, K_T1)]
            if prof in PROFS_COUVERTURE and df_t1i is not None:
                c = df_t2[df_t2.profession == prof]
                ins = OrderedDict()
                for mk, mv in MODES.items():
                    bb = b if mv is None else b[b.mode_exercice == mv]
                    cc = c if mv is None else c[c.mode_exercice == mv]
                    ins[mk] = [int(x or 0) for x in somme(bb, K_T1I)] + [int(cc.praticiens_du_territoire.sum())]
                e['ins'] = ins
            out[prof] = e
        return out

    couloirs = sorted(T4.couloir.dropna().unique())
    idx_c = {c: n for n, c in enumerate(couloirs)}

    def bloc_couloirs(df):
        g = df.groupby(['couloir', 'type_bal'])[K_T4].sum(min_count=1).reset_index()
        return [[idx_c[r.couloir], r.type_bal] + [i(getattr(r, k)) for k in K_T4] for r in g.itertuples()]

    def bloc(fin, t1, t1i, t2sel, t3, t4):
        return OrderedDict(
            p=bloc_prof(t1[t1.fin == fin], t1i[t1i.fin == fin] if t1i is not None else None, t2sel),
            q=somme(t3[t3.fin == fin], K_T3),
            c=bloc_couloirs(t4[t4.fin == fin]))

    def e2_terr(df):
        """Nettoyage : entrées et sorties de BAL (E2), par fenêtre, tous types et BAL personnelles."""
        out = OrderedDict()
        for fin in fins_e2:
            s = df[df.fin == fin]
            out[fin] = OrderedDict(tous=somme(s, K_E2), PER=somme(s[s.type_bal == 'PER'], K_E2))
        return out

    def e3_terr(df):
        out = OrderedDict()
        for fin in fins_e3:
            s = df[df.fin == fin]
            out[fin] = OrderedDict((t, somme(s[s.type_bal == t], K_E3)) for t in TYPES)
            out[fin]['tous'] = somme(s, K_E3)
        return out

    def territoire(codes_struct, codes_insc):
        t1 = T1[T1.departement.isin(codes_struct)]
        t1i = T1I[T1I.dept_inscription.isin(codes_insc)]
        t2s = t2[t2.departement.isin(codes_insc)]
        t3 = T3[T3.departement.isin(codes_struct)]
        t4 = T4[T4.departement.isin(codes_struct)]
        return OrderedDict(
            s=OrderedDict((fin, bloc(fin, t1, t1i, t2s, t3, t4)) for fin in fins),
            e2=e2_terr(E2[E2.departement.isin(codes_struct)]),
            e3=e3_terr(E3[E3.departement.isin(codes_struct)]))

    departements = []
    for code, (nom, reg) in DEPTS.items():
        d = OrderedDict(code=code, nom=nom, region=reg)
        d.update(territoire([code], [code]))
        departements.append(d)
    print('départements :', len(departements))

    regions = []
    for rc, rn in REGIONS.items():
        codes = [c for c, (_, r) in DEPTS.items() if r == rc]
        r = OrderedDict(code=rc, nom=rn, depts=codes)
        r.update(territoire(codes, codes))
        regions.append(r)
    print('régions :', len(regions))

    # France : T1N pour les professions (praticiens dédoublonnés), T1I et T2 complets pour la couverture
    france = OrderedDict()
    france['s'] = OrderedDict()
    for fin in fins:
        b = OrderedDict(
            p=bloc_prof(T1N[T1N.fin == fin], T1I[T1I.fin == fin], t2),
            q=somme(T3[T3.fin == fin], K_T3),
            c=bloc_couloirs(T4[T4.fin == fin]))
        t5 = T5[T5.fin == fin]
        b['t5'] = [i(t5[c].sum()) for c in ['praticiens_national_dedoublonne', 'praticiens_emetteurs_national',
                                            'praticiens_actifs_plafond_national']]
        q3 = Q3[Q3.fin == fin]
        b['q3'] = OrderedDict((t, OrderedDict((r.origine_rattachement, int(r.nb_bal)) for r in q3[q3.type_bal == t].itertuples())) for t in TYPES)
        q4 = Q4[Q4.fin == fin]
        b['q4'] = OrderedDict((t, OrderedDict((r.etat_cx, int(r.nb_bal)) for r in q4[q4.type_bal == t].itertuples())) for t in TYPES)
        ct = CTRL[CTRL.fin == fin]
        b['bal'] = OrderedDict((t, [i(ct[ct.type_bal == t].nb_bal.sum()), i(ct[ct.type_bal == t].nb_actives.sum())]) for t in TYPES)
        france['s'][fin] = b
    france['e2'] = e2_terr(E2)
    france['e3'] = e3_terr(E3)
    # Parc territorialisé (somme des départements, hors NR) : comparaisons au même périmètre
    terr_codes = list(DEPTS.keys())
    france['terr'] = territoire(terr_codes, terr_codes)
    france['nr'] = territoire(['NR'], ['NR'])

    # ------------------------------------------------------------------ établissements
    e1 = E1[E1.fin == fin_e1].copy()
    regroupes = e1[e1.cle_structure.str.startswith('REGROUPE-')]
    e1 = e1[~e1.cle_structure.str.startswith('REGROUPE-')]
    region_of = {c: r for c, (_, r) in DEPTS.items()}
    seuil_cx = cfg.get('seuil_alerte_sans_info_connexion', 0.5)
    etabs = OrderedDict()
    for cle, g in e1.groupby('cle_structure', sort=False):
        r0 = g.iloc[0]
        dept = r0.departement
        idn = r0.id_national if isinstance(r0.id_national, str) else ''
        types = OrderedDict()
        for t in TYPES:
            s = g[g.type_bal == t]
            if len(s):
                types[t] = [i(s[k].sum()) for k in K_E1]
        tot_bal = sum(v[0] or 0 for v in types.values())
        tot_ssinfo = sum(v[K_E1.index('nb_sans_info_connexion')] or 0 for v in types.values())
        op = r0.operateur_principal if isinstance(r0.operateur_principal, str) else ''
        alertes = []
        st = statut_op.get(op)
        if st == 'muet':
            alertes.append(OrderedDict(code='muet'))
        elif st == 'partiel':
            alertes.append(OrderedDict(code='partiel'))
        part_cx = tot_ssinfo / tot_bal if tot_bal else 0
        if tot_bal and part_cx >= seuil_cx:
            alertes.append(OrderedDict(code='connexions', part=round(part_cx, 4)))
        etabs[cle] = OrderedDict(
            cle=cle, finess=idn[1:] if len(idn) == 10 else idn, type_id=r0.type_id_national if isinstance(r0.type_id_national, str) else '',
            nom=r0.raison_sociale if isinstance(r0.raison_sociale, str) else cle, dept=dept, region=region_of.get(dept, 'NR'),
            op=op, nbop=i(r0.nb_operateurs), alertes=alertes, e1=types, e2=OrderedDict(), e3=OrderedDict())
    # Séries E2 alignées sur fins_e2
    idx_e2 = {f: k for k, f in enumerate(fins_e2)}
    hors_e1 = defaultdict(lambda: None)
    for (cle, t), g in E2.groupby(['cle_structure', 'type_bal']):
        if cle not in etabs:
            continue
        serie = [None] * len(fins_e2)
        for r in g.itertuples():
            serie[idx_e2[r.fin]] = [i(getattr(r, k)) for k in K_E2]
        etabs[cle]['e2'][t] = serie
    for (cle, fin, t), g in E3.groupby(['cle_structure', 'fin', 'type_bal']):
        if cle not in etabs:
            continue
        etabs[cle]['e3'].setdefault(fin, OrderedDict())[t] = [i(g[k].sum()) for k in K_E3]
    n_cles_e2 = E2.cle_structure.nunique()
    n_hors = len(set(E2.cle_structure) - set(E1.cle_structure))
    print('établissements : %d (hors regroupements) ; clés E2 absentes de E1 : %d sur %d' % (len(etabs), n_hors, n_cles_e2))

    def taux_act_per(et, k):
        s = et['e2'].get('PER')
        if not s or s[k] is None or not s[k][0] or s[k][0] < seuil:
            return None
        return s[k][1] / s[k][0]

    for et in etabs.values():
        a0, a1 = taux_act_per(et, 0), taux_act_per(et, len(fins_e2) - 1)
        et['evol_act_per'] = None if a0 is None or a1 is None else round(a1 - a0, 5)

    # ------------------------------------------------------------------ top 10
    ki = {k: n for n, k in enumerate(K_E1)}

    def resume(et):
        per = et['e1'].get('PER') or [0] * len(K_E1)
        tous = [sum((v[n] or 0) for v in et['e1'].values()) for n in range(len(K_E1))]
        return OrderedDict(
            cle=et['cle'], nom=et['nom'], dept=et['dept'], finess=et['finess'], type_id=et['type_id'],
            bal_per=per[ki['nb_bal']], inactives_per=per[ki['nb_inactives']], emettrices_per=per[ki['nb_emettrices']],
            inactives_sollicitees=tous[ki['nb_inactives_destinataires']], lignes_recues_inactives=tous[ki['lignes_recues_par_inactives']],
            evol_act_per=et['evol_act_per'], alertes=et['alertes'])

    critere = cfg.get('critere_top_usage', 'inactivite')
    seuil_usage = cfg.get('seuil_bal_per_top_usage', 50)
    classer_abs = cfg.get('classer_mesure_absente', True)

    def tops(liste):
        rs = [resume(e) for e in liste]
        absente = [r for r in rs if any(a['code'] in ('muet', 'partiel') for a in r['alertes'])]
        pool = rs if classer_abs else [r for r in rs if r not in absente]
        ann = sorted([r for r in pool if (r['inactives_sollicitees'] or 0) > 0],
                     key=lambda r: (-(r['inactives_sollicitees'] or 0), -(r['lignes_recues_inactives'] or 0), r['nom']))[:10]
        def score(r):
            if critere == 'non_emission':
                return 1 - r['emettrices_per'] / r['bal_per']
            return r['inactives_per'] / r['bal_per']
        us = [r for r in pool if (r['bal_per'] or 0) >= seuil_usage]
        for r in us:
            r['score'] = round(score(r), 5)
        us = sorted(us, key=lambda r: (-r['score'], -(r['inactives_per'] or 0), r['nom']))[:10]
        out = OrderedDict(annuaire=ann, usage=us)
        if not classer_abs:
            out['mesure_absente'] = absente
        return out

    top10 = OrderedDict(critere_usage=critere, seuil_bal_per=seuil_usage, classer_mesure_absente=classer_abs,
                        fenetre=fin_e1, regions=OrderedDict(), departements=OrderedDict())
    par_region = defaultdict(list)
    par_dept = defaultdict(list)
    for et in etabs.values():
        par_region[et['region']].append(et)
        par_dept[et['dept']].append(et)
    for rc in REGIONS:
        top10['regions'][rc] = tops(par_region.get(rc, []))
    for dc in DEPTS:
        if par_dept.get(dc):
            top10['departements'][dc] = tops(par_dept[dc])

    # ------------------------------------------------------------------ écriture
    out = args.out
    os.makedirs(os.path.join(out, 'etablissements'), exist_ok=True)
    for old in glob.glob(os.path.join(out, 'etablissements', '*.json')):
        os.remove(old)

    def ecrire(nom, obj):
        p = os.path.join(out, nom)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        print('  %-36s %8.0f Ko' % (nom, os.path.getsize(p) / 1024))

    reg_e1 = defaultdict(list)
    for et in etabs.values():
        reg_e1[et['region']].append(et)
    regroupes_reg = defaultdict(list)
    for r in regroupes.itertuples():
        regroupes_reg[region_of.get(r.departement, 'NR')].append(
            OrderedDict(cle=r.cle_structure, dept=r.departement, e1=[i(getattr(r, k)) for k in K_E1]))
    fichiers_etab = OrderedDict()
    for rc, lst in reg_e1.items():
        nom = 'etablissements/%s.json' % rc
        ecrire(nom, OrderedDict(region=rc, fenetre_e1=fin_e1, fins_e2=fins_e2, etablissements=lst, regroupes=regroupes_reg.get(rc, [])))
        fichiers_etab[rc] = nom

    meta = OrderedDict(
        source=cfg.get('source'),
        date_livraison=cfg.get('date_livraison'),
        fenetres=[OrderedDict(fin=f, label=libelle_fenetre(f)) for f in fins],
        premiere=premiere, derniere=derniere,
        fenetre_e1=fin_e1, fins_e1=fins_e1, fins_e2=fins_e2, fins_e3=fins_e3, point_zero=point_zero,
        cles=OrderedDict(t1=K_T1, t1i=K_T1I + ['praticiens_du_territoire'], t3=K_T3, t4=['couloir', 'type_bal'] + K_T4,
                         e1=K_E1, e2=K_E2, e3=K_E3, t5=['praticiens_national_dedoublonne', 'praticiens_emetteurs_national',
                                                       'praticiens_actifs_plafond_national']),
        couloirs=couloirs,
        professions=PROFS, professions_couverture=PROFS_COUVERTURE,
        regions=REGIONS, departements=OrderedDict((c, OrderedDict(nom=n, region=r)) for c, (n, r) in DEPTS.items()),
        seuil_masquage=seuil,
        config=OrderedDict((k, cfg[k]) for k in ['seuil_bal_per_top_usage', 'critere_top_usage', 'classer_mesure_absente',
                                                 'seuil_alerte_sans_info_connexion']),
        ruptures=ruptures, annotations=annotations, q1_mensuel=q1_mensuel,
        operateurs=OrderedDict(mois_point_zero=m_pz, muets=muets, partiels=partiels,
                               nb_etab_muets=sum(1 for e in etabs.values() if any(a['code'] == 'muet' for a in e['alertes'])),
                               nb_etab_partiels=sum(1 for e in etabs.values() if any(a['code'] == 'partiel' for a in e['alertes'])),
                               nb_etab_connexions=sum(1 for e in etabs.values() if any(a['code'] == 'connexions' for a in e['alertes'])),
                               nb_etab=len(etabs)),
        etablissements=OrderedDict(fichiers=fichiers_etab, cles_e2_hors_e1=n_hors, cles_e2=n_cles_e2),
        controles=resultats)
    index = OrderedDict((et['cle'], [et['nom'], et['dept']]) for et in etabs.values())
    ecrire('etablissements/index.json', index)
    meta['definitions'] = DEFINITIONS
    meta['limites'] = LIMITES
    meta['regles_qualite'] = [
        'Ruptures de remontée : pour chaque opérateur dont la médiane mensuelle d’émetteurs est d’au moins %d, un mois est en rupture si ses émetteurs (valeur manquante comptée 0) sont inférieurs à %d %% de cette médiane. Une rupture du mois m touche les fenêtres m et m+1. Les ruptures des opérateurs qui pèsent au moins %d %% du parc national sont marquées comme significatives dans le tableau ci-dessous.'
        % (cfg['rupture_mediane_min_emetteurs'], round(100 * cfg['rupture_seuil_part_mediane']), round(100 * cfg['rupture_poids_min_annotation'])),
        'Opérateur muet : opérateur qui a des BAL au parc et n’a transmis ni émetteur ni connexion sur les deux mois de la fenêtre %s. Opérateur partiel : il n’en a transmis que sur un des deux mois.' % libelle_fenetre(fin_e1),
        'Alerte « connexions non transmises » : au moins %d %% des BAL de l’établissement sont sans information de connexion ; leur activité n’est mesurée que sur l’envoi de messages.' % round(100 * seuil_cx)]
    ecrire('meta.json', meta)
    bio_json = os.path.join(out, 'biologie.json')
    if args.bio_csv:
        ecrire('biologie.json', construire_biologie(T4, args.bio_csv, cfg))
    elif os.path.exists(bio_json):
        os.remove(bio_json)
        print('  biologie.json supprimé (option --bio-csv absente) : la page de travail affichera « Données non chargées »')
    ecrire('france.json', france)
    ecrire('regions.json', regions)
    ecrire('departements.json', departements)
    ecrire('top10.json', top10)
    print('Fenêtres : %s à %s ; point zéro %s ; ruptures annotées : %s' % (
        premiere, derniere, point_zero, ', '.join('%s %s' % (r['nom'], r['mois']) for r in ruptures if r['annotee'])))
    print('Opérateurs muets : %d, partiels : %d ; établissements concernés : %d / %d ; connexions non transmises : %d' % (
        len(muets), len(partiels), meta['operateurs']['nb_etab_muets'], meta['operateurs']['nb_etab_partiels'],
        meta['operateurs']['nb_etab_connexions']))


# ---------------------------------------------------------------------------
# Page de travail « Comptes rendus de biologie, MSS et DMP » (#/travail/biologie)
# ---------------------------------------------------------------------------
COULOIR_BIO = 'Biologie médicale'
BIO_ETATS = ('consolidé', 'estimé', 'historique (non noté)')


def lire_bio(path):
    if not os.path.exists(path):
        sys.exit('Fichier de synthèse biologie introuvable : %s' % path)
    df = pd.read_csv(path, sep=';', decimal=',', encoding='utf-8', dtype={'mois': str, 'etat': str})
    manque = [c for c in ['mois', 'etat', 'dossiers_factures', 'dmp_alimentes', 'taux_alimentation_pct'] if c not in df.columns]
    if manque:
        sys.exit('Synthèse biologie : colonne(s) manquante(s) : %s' % ', '.join(manque))
    df['mois'] = df['mois'].str.strip()
    df['etat'] = df['etat'].str.strip()
    if not df['mois'].str.fullmatch(r'\d{4}-\d{2}').all():
        sys.exit('Synthèse biologie : mois mal formé (attendu AAAA-MM) : %s' % ', '.join(df.loc[~df['mois'].str.fullmatch(r'\d{4}-\d{2}'), 'mois']))
    if df['mois'].duplicated().any():
        sys.exit('Synthèse biologie : mois en double : %s' % ', '.join(df.loc[df['mois'].duplicated(), 'mois']))
    inconnus = sorted(set(df['etat']) - set(BIO_ETATS))
    if inconnus:
        sys.exit('Synthèse biologie : état inconnu : %s' % ', '.join(inconnus))
    return df.sort_values('mois').reset_index(drop=True)


def construire_biologie(T4, bio_path, cfg):
    B = lire_bio(bio_path)
    erreurs = []
    mensuel = []
    for r in B.itertuples():
        calc = r.dmp_alimentes / r.dossiers_factures * 100
        if abs(calc - r.taux_alimentation_pct) > 0.01 + 1e-9:
            erreurs.append('%s : %d / %d × 100 = %.4f, taux du fichier %.2f' % (r.mois, r.dmp_alimentes, r.dossiers_factures, calc, r.taux_alimentation_pct))
        mensuel.append(OrderedDict(mois=r.mois, label=libelle_mois(r.mois.replace('-', 'M')), etat=r.etat,
                                   dossiers_factures=int(r.dossiers_factures), dmp_alimentes=int(r.dmp_alimentes),
                                   taux_alimentation_pct=float(r.taux_alimentation_pct)))
    if erreurs:
        sys.exit('Synthèse biologie : taux d’alimentation du DMP incohérent (tolérance 0,01 point) :\n  ' + '\n  '.join(erreurs))
    par_mois = {m['mois']: m for m in mensuel}

    bio = T4[T4.couloir == COULOIR_BIO]
    if bio.empty:
        sys.exit('T4 : aucune ligne pour le couloir « %s ».' % COULOIR_BIO)
    fenetres, ignorees = [], []
    for fin in sorted(bio.fin.unique()):
        m2 = '%s-%s' % (fin[:4], fin[5:])
        p = mois_precedent(fin)
        m1 = '%s-%s' % (p[:4], p[5:])
        if m1 not in par_mois or m2 not in par_mois:
            ignorees.append(fin)
            continue
        g = bio[bio.fin == fin]
        app = g[g.type_bal == 'APP']
        messages = i(g.lignes_emises.sum(min_count=1))
        messages_app = i(app.lignes_emises.sum(min_count=1))
        dossiers = par_mois[m1]['dossiers_factures'] + par_mois[m2]['dossiers_factures']
        dmp = par_mois[m1]['dmp_alimentes'] + par_mois[m2]['dmp_alimentes']
        fenetres.append(OrderedDict(
            fin=fin, label=libelle_fenetre(fin), mois=[m1, m2],
            messages_bio=messages, messages_bio_app=messages_app,
            bal_app=i(app.total_bal.sum(min_count=1)), bal_app_emettrices=i(app.bal_actives_plancher.sum(min_count=1)),
            dossiers=dossiers, dmp=dmp,
            messages_pour_100_dossiers=(messages / dossiers * 100) if messages is not None and dossiers else None,
            part_app=(messages_app / messages) if messages and messages_app is not None else None,
            part_dmp=dmp / dossiers * 100 if dossiers else None,
            estime=any(par_mois[m]['etat'] == 'estimé' for m in (m1, m2))))
    if not fenetres:
        sys.exit('Aucune fenêtre de T4 n’a ses deux mois dans la synthèse biologie.')
    print('  biologie : %d fenêtres (%s à %s), %d mois (%s à %s)%s' % (
        len(fenetres), fenetres[0]['fin'], fenetres[-1]['fin'], len(mensuel), mensuel[0]['mois'], mensuel[-1]['mois'],
        ' ; fenêtres sans les deux mois : ' + ', '.join(ignorees) if ignorees else ''))
    return OrderedDict(
        source_fichier=os.path.basename(bio_path),
        couloir=COULOIR_BIO,
        date_livraison=cfg.get('date_livraison'),
        annotations=cfg.get('fenetres_estivales', {}),
        fenetres=fenetres, fenetres_ignorees=ignorees, mensuel=mensuel)


if __name__ == '__main__':
    main()
