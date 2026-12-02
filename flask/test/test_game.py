import unittest
from datetime import datetime
from unittest.mock import Mock

from gamestate.deck import Deck
from gamestate.exceptions import PlayerNotInGameError, InvalidCardValueError, StoryDoesNotExistError, \
    InvalidStoryError, GameFinishedError
from gamestate.game import Game
from gamestate.player import Player


EMPTY_INFO = {'history': [], 'total': 0, 'backlog': [], 'current': None, 'agentAccess': False, 'finished': False,
              'finishedAt': None}


def estimated(story_id, estimate, name='', votes=None, ref=None, url=None):
    return {'id': story_id, 'name': name, 'ref': ref, 'url': url, 'estimate': estimate, 'votes': votes or []}


class GameTestCase(unittest.TestCase):
    def test_empty_state(self):
        game = Game('PBR Team Pizza')
        self.assertEqual(game.list_players_uuid(), [])
        self.assertEqual(game.get_deck(), Deck.FIBONACCI)
        self.assertEqual(game.name, 'PBR Team Pizza')
        game2 = Game('PBR Team Pasta', Deck.T_SHIRTS)
        self.assertEqual(game2.get_deck(), Deck.T_SHIRTS)
        self.assertEqual(game2.name, 'PBR Team Pasta')

    def test_set_name(self):
        game = Game('PBR Team Pizza')
        game.name = 'PBR Team Pasta'
        self.assertEqual(game.name, 'PBR Team Pasta')

    def test_set_deck(self):
        game = Game('PBR Team Pizza')
        game.set_deck(Deck.POWERS)
        self.assertEqual(game.get_deck(), Deck.POWERS)

    def test_add_player(self):
        uuid = '47b71b00-e060-47ba-8fae-029f5473794b'
        game = Game('PBR Team Pizza')
        player = Mock()
        game.player_joins(uuid, player)
        self.assertTrue(uuid in game.list_players_uuid())

    def test_remove_player(self):
        uuid = '47b71b00-e060-47ba-8fae-029f5473794b'
        game = Game('PBR Team Pizza')
        player = Mock()
        game.player_joins(uuid, player)
        self.assertTrue(uuid in game.list_players_uuid())
        game.player_leaves(uuid)
        self.assertTrue(uuid not in game.list_players_uuid())

    def test_list_players(self):
        game = Game('PBR Team Pizza')
        uuid1 = '2c6f0ffa-ad57-47b7-bb34-2275d05018cf'
        player1 = Mock()
        game.player_joins(uuid1, player1)
        uuid2 = '1499d88f-7841-47f1-a734-10a638bd4884'
        player2 = Mock()
        game.player_joins(uuid2, player2)
        self.assertEqual(game.list_players(), [(uuid1, player1), (uuid2, player2)])

    def test_list_players_uuid(self):
        game = Game('PBR Team Pizza')
        uuid1 = '2c6f0ffa-ad57-47b7-bb34-2275d05018cf'
        player1 = Mock()
        game.player_joins(uuid1, player1)
        uuid2 = '1499d88f-7841-47f1-a734-10a638bd4884'
        player2 = Mock()
        game.player_joins(uuid2, player2)
        self.assertEqual(game.list_players_uuid(), [uuid1, uuid2])

    def test_get_player(self):
        game = Game('PBR Team Pizza')
        uuid1 = '2c6f0ffa-ad57-47b7-bb34-2275d05018cf'
        player1 = Mock()
        game.player_joins(uuid1, player1)
        self.assertEqual(game.get_player(uuid1), player1)

        uuid2 = '0f6b59d5-6765-4be1-b196-760c654729a6'
        with self.assertRaises(PlayerNotInGameError) as ex:
            game.get_player(uuid2)
        self.assertEqual(str(ex.exception), f'Player with UUID {uuid2} is not in this game')

    def test_player_picks(self):
        game = Game('PBR Team Pizza', Deck.POWERS)
        uuid1 = '2c6f0ffa-ad57-47b7-bb34-2275d05018cf'
        uuid2 = '0f6b59d5-6765-4be1-b196-760c654729a6'
        player_mock = Mock()
        game.player_joins(uuid1, player_mock)
        game.player_picks(uuid1, 8)
        player_mock.set_hand.assert_called_with(8)

        game.player_picks(uuid1, None)
        player_mock.set_hand.assert_called_with(None)

        with self.assertRaises(PlayerNotInGameError) as ex1:
            game.player_picks(uuid2, 8)
        self.assertEqual(str(ex1.exception), f'Player with UUID {uuid2} is not in this game')

        with self.assertRaises(InvalidCardValueError) as ex2:
            game.player_picks(uuid1, 13)
        self.assertEqual(str(ex2.exception), 'Card value 13 is not valid. Current deck is POWERS')

    def test_end_turn(self):
        game = Game('PBR Team Pizza')
        player_1 = Mock()
        game.player_joins('j', player_1)
        player_2 = Mock()
        game.player_joins('p', player_2)
        spectator_1 = Mock()
        game.player_joins('d', spectator_1)
        game.end_turn()
        player_1.clear_hand.assert_called()
        player_2.clear_hand.assert_called()
        spectator_1.clear_hand.assert_called()

    def test_end_turn_should_set_revealed_as_false(self):
        game = Game('PBR Team Pizza')
        self.assertFalse(game.get_revealed())
        game.reveal_hands()
        self.assertTrue(game.get_revealed())
        game.end_turn()
        self.assertFalse(game.get_revealed())


    def test_setting_deck_should_clear_hands(self):
        game = Game('PBR Team Pizza')
        player_1 = Mock()
        game.player_joins('j', player_1)
        player_2 = Mock()
        game.player_joins('p', player_2)
        spectator_1 = Mock()
        game.player_joins('d', spectator_1)
        game.set_deck(Deck.POWERS)
        player_1.clear_hand.assert_called()
        player_2.clear_hand.assert_called()
        spectator_1.clear_hand.assert_called()

    def test_setting_deck_should_set_revealed_as_false(self):
        game = Game('PBR Team Pizza')
        game.reveal_hands()
        self.assertTrue(game.get_revealed())
        game.set_deck(Deck.POWERS)
        self.assertFalse(game.get_revealed())

    def test_setting_deck_should_not_clear_hands_when_deck_is_the_same(self):
        game = Game('PBR Team Pizza', Deck.POWERS)
        player_1 = Mock()
        game.player_joins('j', player_1)
        player_2 = Mock()
        game.player_joins('p', player_2)
        spectator_1 = Mock()
        game.player_joins('d', spectator_1)
        game.set_deck(Deck.POWERS)
        player_1.clear_hand.assert_not_called()
        player_2.clear_hand.assert_not_called()
        spectator_1.clear_hand.assert_not_called()

    def test_setting_deck_should_no_set_revealed_as_false_if_deck_is_the_same(self):
        game = Game('PBR Team Pizza', Deck.POWERS)
        game.reveal_hands()
        self.assertTrue(game.get_revealed())
        game.set_deck(Deck.POWERS)
        self.assertTrue(game.get_revealed())

    def test_is_game_empty(self):
        uuid = '47b71b00-e060-47ba-8fae-029f5473794b'
        game = Game('PBR Team Pizza')
        self.assertTrue(game.is_game_empty())
        player = Mock()
        game.player_joins(uuid, player)
        self.assertFalse(game.is_game_empty())
        game.player_leaves(uuid)
        self.assertTrue(game.is_game_empty())

    def test_get_non_spectator_players(self):
        game = Game('PBR Team Pizza')
        player_1 = Mock()
        player1_conf = {'spectator': False}
        player_1.configure_mock(**player1_conf)
        game.player_joins('j', player_1)
        player_2 = Mock()
        player2_conf = {'spectator': False}
        player_2.configure_mock(**player2_conf)
        game.player_joins('p', player_2)
        spectator_1 = Mock()
        spectator_conf = {'spectator': True}
        spectator_1.configure_mock(**spectator_conf)
        game.player_joins('d', spectator_1)
        self.assertEqual(game.get_non_spectator_players(), [player_1, player_2])

    def test_all_players_have_picked_card(self):
        game = Game('PBR Team Pizza')
        player_1 = Mock()
        player1_conf = {'spectator': False, 'has_picked_card.return_value': True}
        player_1.configure_mock(**player1_conf)
        game.player_joins('j', player_1)

        player_2 = Mock()
        player2_conf = {'spectator': False, 'has_picked_card.return_value': False}
        player_2.configure_mock(**player2_conf)
        game.player_joins('p', player_2)

        spectator_1 = Mock()
        spectator_conf = {'spectator': True, 'has_picked_card.return_value': False}
        spectator_1.configure_mock(**spectator_conf)
        game.player_joins('d', spectator_1)
        self.assertFalse(game.has_all_players_picked_card())

        player2_conf['has_picked_card.return_value'] = True
        player_2.configure_mock(**player2_conf)
        self.assertTrue(game.has_all_players_picked_card())

    def test_state_when_revealed_is_false(self):
        game = Game('PBR Team Pizza')
        player_1 = Mock()
        player1_state = {'name': 'John', 'spectator': False, 'hasPicked': True}
        player_1.configure_mock(**{'state.return_value': player1_state})
        game.player_joins('j', player_1)
        player_2 = Mock()
        player2_state = {'name': 'Peter', 'spectator': False, 'hasPicked': False}
        player_2.configure_mock(**{'state.return_value': player2_state})
        game.player_joins('p', player_2)
        spectator_1 = Mock()
        spectator1_state = {'name': 'Daisy', 'spectator': True, 'hasPicked': False}
        spectator_1.configure_mock(**{'state.return_value': spectator1_state})
        game.player_joins('d', spectator_1)

        self.assertEqual(game.state(), {
            'j': player1_state,
            'p': player2_state,
            'd': spectator1_state,
        })

    def test_state_when_revealed_is_true(self):
        game = Game('PBR Team Pizza')
        player_1 = Mock()
        player1_state = {'name': 'John', 'spectator': False, 'hand': 3, 'hasPicked': True}
        player_1.configure_mock(**{'state_with_hand.return_value': player1_state})
        game.player_joins('j', player_1)
        player_2 = Mock()
        player2_state = {'name': 'Peter', 'spectator': False, 'hand': None, 'hasPicked': False}
        player_2.configure_mock(**{'state_with_hand.return_value': player2_state})
        game.player_joins('p', player_2)
        spectator_1 = Mock()
        spectator1_state = {'name': 'Daisy', 'spectator': True, 'hand': None, 'hasPicked': False}
        spectator_1.configure_mock(**{'state_with_hand.return_value': spectator1_state})
        game.player_joins('d', spectator_1)

        game.reveal_hands()
        self.assertEqual(game.state(), {
            'j': player1_state,
            'p': player2_state,
            'd': spectator1_state,
        })

    def test_state_when_revealed_is_true_then_false(self):
        game = Game('PBR Team Pizza')
        player_1 = Mock()
        player1_state = {'name': 'John', 'spectator': False, 'hasPicked': True}
        player1_state_with_hand = {'name': 'John', 'spectator': False, 'hand': 3}
        player_1.configure_mock(**{'state.return_value': player1_state,
                                   'state_with_hand.return_value': player1_state_with_hand})
        game.player_joins('j', player_1)
        player_2 = Mock()
        player2_state = {'name': 'Peter', 'spectator': False, 'hasPicked': False}
        player2_state_with_hand = {'name': 'Peter', 'spectator': False, 'hand': None}
        player_2.configure_mock(**{'state.return_value': player2_state,
                                   'state_with_hand.return_value': player2_state_with_hand})
        game.player_joins('p', player_2)
        spectator_1 = Mock()
        spectator1_state = {'name': 'Daisy', 'spectator': True, 'hasPicked': False}
        spectator1_state_with_hand = {'name': 'Daisy', 'spectator': True, 'hand': None}
        spectator_1.configure_mock(**{'state.return_value': spectator1_state,
                                      'state_with_hand.return_value': spectator1_state_with_hand})
        game.player_joins('d', spectator_1)

        self.assertEqual(game.state(), {
            'j': player1_state,
            'p': player2_state,
            'd': spectator1_state,
        })

        game.reveal_hands()
        self.assertEqual(game.state(), {
            'j': player1_state_with_hand,
            'p': player2_state_with_hand,
            'd': spectator1_state_with_hand,
        })

        game.end_turn()
        self.assertEqual(game.state(), {
            'j': player1_state,
            'p': player2_state,
            'd': spectator1_state,
        })

    def test_reveal_hand(self):
        game = Game('PBR Team Pizza')
        self.assertFalse(game.get_revealed())
        game.reveal_hands()
        self.assertTrue(game.get_revealed())

    def test_game_info(self):
        game_name1 = 'Fizz'
        game1 = Game(game_name1)
        self.assertEqual(game1.info(), {'name': game_name1, 'deck': 'FIBONACCI', 'revealed': False, **EMPTY_INFO})

        game_name2 = 'Buzz'
        game2 = Game(game_name2, Deck.POWERS)
        self.assertEqual(game2.info(), {'name': game_name2, 'deck': 'POWERS', 'revealed': False, **EMPTY_INFO})
        game2.reveal_hands()
        self.assertEqual(game2.info(), {'name': game_name2, 'deck': 'POWERS', 'revealed': True, **EMPTY_INFO})
        game2.end_turn()
        self.assertEqual(game2.info(), {'name': game_name2, 'deck': 'POWERS', 'revealed': False, **EMPTY_INFO})

    def _game_with_votes(self, deck, *hands):
        game = Game('Estimates', deck)
        for i, hand in enumerate(hands):
            game.player_joins(f'p{i}', Player(f'P{i}', False))
            if hand is not None:
                game.player_picks(f'p{i}', hand)
        return game

    def test_reveal_records_the_most_picked_card(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5, 5, 8)
        self.assertEqual(game.get_history(), [])
        game.reveal_hands()
        self.assertEqual(game.get_history(), [estimated(1, 5, votes=[
            {'player': 'P2', 'card': 8}, {'player': 'P0', 'card': 5}, {'player': 'P1', 'card': 5}])])
        self.assertEqual(game.get_total(), 5)

    def test_revealing_twice_records_once(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        game.reveal_hands()
        game.reveal_hands()
        self.assertEqual(len(game.get_history()), 1)

    def test_every_revealed_turn_is_recorded(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5, 5)
        for card in (5, 8, 8):
            for pid in ('p0', 'p1'):
                game.player_picks(pid, card)
            game.reveal_hands()
            game.end_turn()
        self.assertEqual([entry['estimate'] for entry in game.get_history()], [5, 8, 8])
        self.assertEqual([entry['id'] for entry in game.get_history()], [1, 2, 3])
        self.assertEqual(game.get_total(), 21)

    def test_tie_records_the_highest_card(self):
        game = self._game_with_votes(Deck.MODIFIED_FIBONACCI, 0.5, 3)
        game.reveal_hands()
        self.assertEqual(game.get_history()[0]['estimate'], 3)

    def test_spectators_and_missing_votes_are_ignored(self):
        game = self._game_with_votes(Deck.FIBONACCI, 3, None)
        game.player_joins('spectator', Player('Spectator', True))
        game.reveal_hands()
        self.assertEqual(game.get_history()[0]['estimate'], 3)

    def test_nothing_is_recorded_when_nobody_voted(self):
        game = self._game_with_votes(Deck.FIBONACCI, None, None)
        game.reveal_hands()
        game.end_turn()
        self.assertEqual(game.get_history(), [])
        self.assertEqual(game.get_total(), 0)

    def test_ending_a_turn_without_reveal_records_nothing(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        game.end_turn()
        self.assertEqual(game.get_history(), [])

    def test_total_with_decimals(self):
        game = self._game_with_votes(Deck.MODIFIED_FIBONACCI, 0.5)
        for _ in range(3):
            game.player_picks('p0', 0.5)
            game.reveal_hands()
            game.end_turn()
        self.assertEqual(game.get_total(), 1.5)

    def test_update_story(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        for _ in range(2):
            game.reveal_hands()
            game.end_turn()
            game.player_picks('p0', 5)
        game.update_story(1, name='  Renamed  ')
        game.update_story(2, estimate=13)
        votes = [{'player': 'P0', 'card': 5}]
        self.assertEqual(game.get_history(), [estimated(1, 5, 'Renamed', votes), estimated(2, 13, '', votes)])
        self.assertEqual(game.get_total(), 18)
        game.update_story(1, name='', estimate=8)
        self.assertEqual(game.get_history()[0], estimated(1, 8, '', votes))

    def test_update_story_truncates_the_name(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        game.reveal_hands()
        game.update_story(1, name='x' * 500)
        self.assertEqual(len(game.get_history()[0]['name']), 100)

    def test_update_story_validation(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        game.reveal_hands()
        for story_id in (0, 2, -1, 'x', None, True):
            with self.assertRaises(StoryDoesNotExistError):
                game.update_story(story_id, name='x')
        for estimate in (4, True, '5'):
            with self.assertRaises(InvalidCardValueError):
                game.update_story(1, estimate=estimate)
        with self.assertRaises(InvalidStoryError):
            game.update_story(1, name=42)
        self.assertEqual(game.get_history(), [estimated(1, 5, votes=[{'player': 'P0', 'card': 5}])])

    def test_delete_story_keeps_the_ids_of_the_others(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        for _ in range(3):
            game.reveal_hands()
            game.end_turn()
            game.player_picks('p0', 5)
        game.delete_story(2)
        self.assertEqual([entry['id'] for entry in game.get_history()], [1, 3])
        game.update_story(3, name='Still the third one')
        self.assertEqual(game.get_history()[1]['name'], 'Still the third one')
        with self.assertRaises(StoryDoesNotExistError):
            game.delete_story(2)
        game.reveal_hands()
        game.end_turn()
        # ids are never reused
        self.assertEqual([entry['id'] for entry in game.get_history()], [1, 3, 4])

    def test_deck_change_clears_the_history(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        game.reveal_hands()
        game.set_deck(Deck.FIBONACCI)
        self.assertEqual(len(game.get_history()), 1)
        game.set_deck(Deck.POWERS)
        self.assertEqual(game.get_history(), [])

    # Backlog

    def test_reveal_estimates_the_next_story_of_the_backlog(self):
        game = self._game_with_votes(Deck.FIBONACCI, 3, 5)
        result = game.add_to_backlog([{'name': ' Login   timeout ', 'ref': 'ABC-1', 'url': 'https://example.com/1'},
                                      {'name': 'Export'}])
        self.assertEqual(result, {'added': [1, 2], 'skipped': []})
        self.assertEqual(game.get_current_story(), {'id': 1, 'name': 'Login timeout', 'ref': 'ABC-1',
                                                    'url': 'https://example.com/1'})
        game.reveal_hands()
        # the story estimated by the turn stays the current one until the next turn
        self.assertEqual(game.get_current_story()['estimate'], 5)
        self.assertEqual(game.get_history(), [estimated(1, 5, 'Login timeout', [
            {'player': 'P1', 'card': 5}, {'player': 'P0', 'card': 3}], 'ABC-1', 'https://example.com/1')])
        self.assertEqual([story['name'] for story in game.get_backlog()], ['Export'])
        game.end_turn()
        self.assertEqual(game.get_current_story()['name'], 'Export')

    def test_reveal_without_votes_keeps_the_story_in_the_backlog(self):
        game = self._game_with_votes(Deck.FIBONACCI, None)
        game.add_to_backlog([{'name': 'A'}])
        game.reveal_hands()
        self.assertEqual(game.get_history(), [])
        self.assertEqual(game.get_current_story()['name'], 'A')

    def test_reveal_with_an_empty_backlog_records_an_unnamed_story(self):
        game = self._game_with_votes(Deck.FIBONACCI, 8)
        game.add_to_backlog([{'name': 'A'}])
        for _ in range(2):
            game.player_picks('p0', 8)
            game.reveal_hands()
            game.end_turn()
        self.assertEqual([(story['id'], story['name']) for story in game.get_history()], [(1, 'A'), (2, '')])
        self.assertIsNone(game.get_current_story())

    def test_add_to_backlog_skips_known_refs_and_validates_everything_first(self):
        game = Game('Backlog')
        game.add_to_backlog([{'name': 'A', 'ref': 'ABC-1'}])
        result = game.add_to_backlog([{'name': 'A again', 'ref': 'abc-1'}, {'name': 'B', 'ref': 'ABC-2'},
                                      {'name': 'B twice', 'ref': 'ABC-2'}, {'ref': 'ABC-3'}])
        self.assertEqual(result['added'], [2, 3])
        self.assertEqual([skipped['ref'] for skipped in result['skipped']], ['abc-1', 'ABC-2'])
        for invalid in ([{'name': 'ok'}, {'name': ''}], [{'name': 'x', 'url': 'javascript:alert(1)'}],
                        [{'name': 'x', 'url': 'ftp://example.com'}], [{'name': 'x', 'ref': 5}], ['x'], 'x',
                        [{'name': 7}]):
            with self.assertRaises(InvalidStoryError):
                game.add_to_backlog(invalid)
        self.assertEqual(len(game.get_backlog()), 3)
        long_name = game.add_to_backlog([{'name': 'x' * 500, 'ref': 'y' * 500}])['added'][0]
        story = game.get_backlog()[-1]
        self.assertEqual((story['id'], len(story['name']), len(story['ref'])), (long_name, 100, 50))

    def test_backlog_size_is_limited(self):
        game = Game('Backlog')
        result = game.add_to_backlog([{'name': f'S{i}'} for i in range(205)])
        self.assertEqual(len(result['added']), 200)
        self.assertEqual(len(result['skipped']), 5)
        self.assertEqual(len(game.get_backlog()), 200)

    def test_move_skip_and_clear_the_backlog(self):
        game = Game('Backlog')
        game.add_to_backlog([{'name': name} for name in 'ABCD'])
        names = lambda: ''.join(story['name'] for story in game.get_backlog())
        game.move_story(4, 1)
        self.assertEqual(names(), 'DABC')
        game.move_story(4, 99)
        self.assertEqual(names(), 'ABCD')
        game.move_story(1, 0)
        self.assertEqual(names(), 'ABCD')
        game.skip_story()
        self.assertEqual(names(), 'BCDA')
        for story_id, position in ((99, 1), (1, 'x'), (1, True)):
            with self.assertRaises((StoryDoesNotExistError, InvalidStoryError)):
                game.move_story(story_id, position)
        game.clear_backlog()
        self.assertEqual(game.get_backlog(), [])
        game.skip_story()  # nothing to skip

    def test_requeue_puts_an_estimated_story_back_on_top(self):
        game = self._game_with_votes(Deck.FIBONACCI, 13)
        game.add_to_backlog([{'name': 'Big', 'ref': 'ABC-9'}, {'name': 'Next'}])
        game.reveal_hands()
        game.requeue_story(1)
        self.assertEqual(game.get_history(), [])
        self.assertEqual(game.get_backlog()[0], {'id': 1, 'name': 'Big', 'ref': 'ABC-9', 'url': None})
        self.assertEqual(game.get_current_story()['id'], 1)
        with self.assertRaises(InvalidStoryError):
            game.requeue_story(1)  # not estimated anymore
        with self.assertRaises(InvalidStoryError):
            game.update_story(1, estimate=5)  # a story of the backlog has no estimate
        game.end_turn()
        game.player_picks('p0', 8)
        game.reveal_hands()
        self.assertEqual(game.get_history()[0]['estimate'], 8)

    def test_delete_a_story_of_the_backlog(self):
        game = Game('Backlog')
        game.add_to_backlog([{'name': 'A'}, {'name': 'B'}])
        game.update_story(2, name='Renamed')
        game.delete_story(1)
        self.assertEqual(game.get_backlog(), [{'id': 2, 'name': 'Renamed', 'ref': None, 'url': None}])

    def test_deck_change_keeps_the_backlog(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        game.add_to_backlog([{'name': 'A'}, {'name': 'B'}])
        game.reveal_hands()
        game.set_deck(Deck.T_SHIRTS)
        self.assertEqual(game.get_history(), [])
        self.assertEqual([story['name'] for story in game.get_backlog()], ['B'])
        self.assertEqual(game.get_current_story()['name'], 'B')

    def test_a_finished_session_cannot_change_its_stories_nor_vote(self):
        game = Game('Sprint')
        game.player_joins('p1', Player('Alice', False))
        game.add_to_backlog([{'name': 'Login'}, {'name': 'Export'}])
        game.player_picks('p1', 5)
        game.reveal_hands()
        game.finish(datetime(2026, 12, 2, 15, 30))

        info = game.info()
        self.assertEqual((info['finished'], info['finishedAt'], info['revealed']), (True, '2026-12-02T15:30:00Z', False))
        self.assertFalse(game.get_player('p1').has_picked_card(), 'the cards are put away')
        for change in (lambda: game.add_to_backlog([{'name': 'New'}]), lambda: game.update_story(1, name='x'),
                       lambda: game.update_story(1, estimate=8), lambda: game.delete_story(1),
                       lambda: game.move_story(2, 1), game.skip_story, lambda: game.requeue_story(1),
                       game.clear_backlog, lambda: game.player_picks('p1', 3), lambda: game.set_deck(Deck.POWERS),
                       game.reveal_hands):
            with self.assertRaises(GameFinishedError):
                change()
        self.assertEqual(len(game.get_history()), 1)
        self.assertEqual([story['name'] for story in game.get_backlog()], ['Export'])
        game.player_picks('p1', None)  # putting a card back is harmless
        game.set_deck(Deck.FIBONACCI)  # the same deck: nothing changes
        game.finish(datetime(2026, 12, 3))
        self.assertEqual(game.info()['finishedAt'], '2026-12-02T15:30:00Z', 'finishing again keeps the first time')

    def test_stories_can_be_restored(self):
        game = self._game_with_votes(Deck.FIBONACCI, 5)
        game.add_to_backlog([{'name': 'A', 'ref': 'R-1'}, {'name': 'B'}, {'name': 'C'}])
        game.reveal_hands()
        game.end_turn()
        restored = Game('Restored', Deck.FIBONACCI, game.stories())
        self.assertEqual(restored.get_history(), game.get_history())
        self.assertEqual(restored.get_backlog(), game.get_backlog())
        self.assertEqual(restored.add_to_backlog([{'name': 'D'}])['added'], [4])


if __name__ == '__main__':
    unittest.main()
