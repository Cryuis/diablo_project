import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call

from main import GridGame, MELEE_ATTACK_INTERVAL, MELEE_DAMAGE
from obj.pr_dummy.pr_dummy import (
    PRACTICE_DUMMY_MAX_HEALTH,
    PRACTICE_DUMMY_RESPAWN_DELAY,
    PracticeDummy,
)
from world_editor.world_data import new_world


class DummyCombatTests(unittest.TestCase):
    def make_game(self, player_position=(0.0, 3.0)):
        game = GridGame.__new__(GridGame)
        game.world = new_world()
        game.player = SimpleNamespace(
            x=player_position[0],
            y=player_position[1],
            move_target=None,
            move_to=Mock(),
            attack=Mock(),
            animation=SimpleNamespace(
                facing="s",
                direction_for_delta=Mock(return_value="s"),
            ),
        )
        game.move_path = []
        game.practice_dummy = Mock()
        game.attack_target = None
        game.attack_button_held = False
        game.attack_pending = False
        game.attack_cooldown = 0.0
        game.attack_effect_remaining = 0.0
        game.attack_effect_target = None
        return game

    def test_attack_approaches_an_open_adjacent_tile(self):
        game = self.make_game()
        target = (3, 3)
        game.world["tiles"][target[1]][target[0]]["practice_dummy"] = True

        game.start_attack(target)

        self.assertEqual(target, game.attack_target)
        self.assertTrue(game.attack_button_held)
        self.assertTrue(game.move_path)
        self.assertEqual(
            1,
            max(
                abs(game.move_path[-1][0] - target[0]),
                abs(game.move_path[-1][1] - target[1]),
            ),
        )

    def test_holding_attack_repeats_hits_on_the_interval(self):
        game = self.make_game((2.0, 3.0))
        target = (3, 3)
        game.world["tiles"][target[1]][target[0]]["practice_dummy"] = True
        game.practice_dummy.take_damage.return_value = MELEE_DAMAGE
        game.attack_target = target
        game.attack_button_held = True
        game.attack_pending = True

        game.update_attack(0)
        game.update_attack(MELEE_ATTACK_INTERVAL)

        self.assertEqual(
            [call(MELEE_DAMAGE), call(MELEE_DAMAGE)],
            game.practice_dummy.take_damage.call_args_list,
        )

    def test_practice_dummy_health_recovers_after_depletion(self):
        dummy = PracticeDummy.__new__(PracticeDummy)
        dummy.health = 10
        dummy.respawn_remaining = 0.0
        dummy.damage_amount = 0
        dummy.damage_text_remaining = 0.0
        dummy.animation = Mock()

        self.assertEqual(10, dummy.take_damage(MELEE_DAMAGE))
        self.assertEqual(0, dummy.health)
        self.assertEqual(
            PRACTICE_DUMMY_RESPAWN_DELAY,
            dummy.respawn_remaining,
        )

        dummy.update(PRACTICE_DUMMY_RESPAWN_DELAY)

        self.assertEqual(PRACTICE_DUMMY_MAX_HEALTH, dummy.health)


if __name__ == "__main__":
    unittest.main()
