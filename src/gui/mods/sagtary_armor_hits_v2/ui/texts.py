# -*- coding: utf-8 -*-
"""The page's own texts: only those the client does not have."""
from __future__ import absolute_import, division, print_function

from helpers import getClientLanguage

# The mod's name, the same in every language: the button's and the page's title.
NAME = u'Armor Hits v2'

# {key: {language: text}}; English for a language that is not here.
_TEXTS = {
    # The button's description.
    'description': {
        'en': u'Hits received and dealt in battle',
        'ru': u'Попадания по вам и ваши попадания в бою',
        'bg': u'Попадения по вас и вашите попадения в бой',
        'cs': u'Zásahy do vás a vaše zásahy v bitvě',
        'da': u'Modtagne og givne træffere i kamp',
        'de': u'Erhaltene und verursachte Treffer im Gefecht',
        'el': u'Πλήγματα που δεχτήκατε και προκαλέσατε στη μάχη',
        'es': u'Impactos recibidos y causados en batalla',
        'fi': u'Taistelussa saadut ja annetut osumat',
        'fr': u'Coups reçus et infligés en bataille',
        'hr': u'Pogoci po vama i vaši pogoci u bitci',
        'hu': u'Csatában kapott és leadott találatok',
        'it': u'Colpi subiti e inflitti in battaglia',
        'lt': u'Gauti ir padaryti pataikymai mūšyje',
        'lv': u'Kaujā saņemtie un raidītie trāpījumi',
        'nl': u'Ontvangen en toegebrachte treffers in het gevecht',
        'no': u'Mottatte og gitte treff i kamp',
        'pl': u'Trafienia otrzymane i zadane w bitwie',
        'pt': u'Impactos recebidos e causados em batalha',
        'ro': u'Lovituri primite și provocate în luptă',
        'sr': u'Pogoci po vama i vaši pogoci u borbi',
        'sv': u'Mottagna och utdelade träffar i strid',
        'tr': u'Savaşta alınan ve verilen isabetler',
        'uk': u'Влучання по вас і ваші влучання в бою',
    },
    # The battle selector without battles.
    'no_battles': {
        'en': u'No battles yet',
        'ru': u'Боёв пока нет',
        'bg': u'Все още няма битки',
        'cs': u'Zatím žádné bitvy',
        'da': u'Ingen kampe endnu',
        'de': u'Noch keine Gefechte',
        'el': u'Δεν υπάρχουν μάχες ακόμα',
        'es': u'Aún no hay batallas',
        'fi': u'Ei vielä taisteluita',
        'fr': u"Aucune bataille pour l'instant",
        'hr': u'Još nema bitaka',
        'hu': u'Még nincs csata',
        'it': u'Ancora nessuna battaglia',
        'lt': u'Mūšių dar nėra',
        'lv': u'Kauju vēl nav',
        'nl': u'Nog geen gevechten',
        'no': u'Ingen kamper ennå',
        'pl': u'Brak bitew',
        'pt': u'Ainda sem batalhas',
        'ro': u'Încă nu există bătălii',
        'sr': u'Još nema borbi',
        'sv': u'Inga strider än',
        'tr': u'Henüz savaş yok',
        'uk': u'Боїв поки немає',
    },
}


def text(key):
    """Return the text in the client's language."""
    texts = _TEXTS[key]
    return texts.get(getClientLanguage(), texts['en'])
