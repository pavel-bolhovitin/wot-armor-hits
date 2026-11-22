# -*- coding: utf-8 -*-
"""currentBattle: the battle the player is in, from the store by the id the client gives (the avatar's
arenaUniqueID). Out of battle the player is the account, without the id: no battle."""
import BigWorld


def currentBattle(store):
    # store: store/battles.BattleStore. The battle (store/battle.Battle); None out of battle or when the store has
    # not it.
    return store.get(getattr(BigWorld.player(), 'arenaUniqueID', None))
