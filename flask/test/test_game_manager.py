import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from peewee import SqliteDatabase

from gamestate.deck import Deck
from gamestate.exceptions import GameDoesNotExistError, DeckDoesNotExistError, \
    GameNotOngoingError, GameFinishedError, GameNotFinishedError
from gamestate.game_manager import GameManager
from gamestate.models import StoredGame, StoredStory, RoomAgentAccess, RoomActivity, database_proxy, create_tables


class GameManagerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        test_db = SqliteDatabase(':memory:')
        database_proxy.initialize(test_db)
        if database_proxy.is_closed():
            database_proxy.connect()
        create_tables()

    def test_create(self):
        gm = GameManager()
        name = 'PBR Team Pizza'
        game_id = gm.create(name)
        self.assertIsNotNone(game_id)
        # should not raise an exception because the UUID is invalid
        self.assertIsNotNone(uuid.UUID(game_id))
        self.assertTrue(game_id in gm.games.keys())
        game = gm.games.get(game_id)
        self.assertEqual(game.name, name)
        # should have an entry in db
        stored_game = StoredGame.get(StoredGame.uuid == game_id)
        self.assertEqual(stored_game.uuid, uuid.UUID(game_id))
        self.assertEqual(stored_game.name, name)
        self.assertEqual(stored_game.deck, 'FIBONACCI')

    def test_create_other_deck(self):
        gm = GameManager()
        name = 'PBR Team Pizza'
        deck_name = 'POWERS'
        game_id = gm.create(name, deck_name)
        self.assertIsNotNone(game_id)
        # should not raise an exception because the UUID is invalid
        self.assertIsNotNone(uuid.UUID(game_id))
        self.assertTrue(game_id in gm.games.keys())
        game = gm.games.get(game_id)
        self.assertEqual(game.name, name)
        # should have an entry in db
        stored_game = StoredGame.get(StoredGame.uuid == game_id)
        self.assertEqual(stored_game.uuid, uuid.UUID(game_id))
        self.assertEqual(stored_game.name, name)
        self.assertEqual(stored_game.deck, deck_name)

    def test_create_invalid_deck(self):
        gm = GameManager()
        name = 'PBR Team Pizza'
        deck_name = 'PIZZA'
        with self.assertRaises(DeckDoesNotExistError) as ex:
            gm.create(name, deck_name)
        self.assertEqual(str(ex.exception), f'Deck {deck_name} does not exist')

    def test_get_from_memory(self):
        gm = GameManager()
        game_mock1 = Mock()
        game_mock2 = Mock()
        gm.games = {'uuid1': game_mock1, 'uuid2': game_mock2}
        self.assertEqual(gm.get('uuid1'), game_mock1)
        self.assertEqual(gm.get('uuid2'), game_mock2)

    def test_get_from_db(self):
        game_id = str(uuid.uuid4())
        name = 'PBR Pizza'
        deck = 'POWERS'
        StoredGame.create(uuid=game_id, name=name, deck=deck)
        gm = GameManager()
        game = gm.get(game_id)
        self.assertEqual(game.name, name)
        self.assertEqual(game.get_deck(), Deck[deck])

        game_id2 = str(uuid.uuid4())
        with self.assertRaises(GameDoesNotExistError) as ex:
            gm.get(game_id2)
        self.assertEqual(str(ex.exception), f'Game {game_id2} does not exist')

    def test_set_deck(self):
        game_id = str(uuid.uuid4())
        name = 'PBR Pizza'
        deck = 'FIBONACCI'
        StoredGame.create(uuid=game_id, name=name, deck=deck)

        gm = GameManager()
        game_mock = Mock(**{'info.return_value': {'name': name, 'deck': deck}, 'state.return_value': {'foo': 'bar'},
                            'stories.return_value': []})
        gm.games = {game_id: game_mock}

        with self.assertRaises(DeckDoesNotExistError) as ex1:
            gm.set_deck(game_id, 'holdem')
        self.assertEqual(str(ex1.exception), 'Deck holdem does not exist')
        with self.assertRaises(GameNotOngoingError) as ex2:
            gm.set_deck('uuid2', 'POWERS')
        self.assertEqual(str(ex2.exception), 'Game uuid2 is not ongoing')

        game_info, game_state = gm.set_deck(game_id, 'POWERS')
        game_mock.set_deck.assert_called_with(Deck.POWERS)
        game_mock.info.assert_called()
        game_mock.state.assert_called()
        self.assertEqual(game_info, {'name': name, 'deck': deck})
        self.assertEqual(game_state, {'foo': 'bar'})
        stored_game = StoredGame.get(StoredGame.uuid == uuid.UUID(game_id))
        self.assertEqual(stored_game.deck, 'POWERS')

    def test_join_game(self):
        gm = GameManager()
        game_mock = Mock(**{'state.return_value': "{'foo': 'bar'}", 'info.return_value': "{'fizz': 'buzz'}"})
        gm.games = {'uuid1': game_mock}

        player_name = 'Peter'
        player_id = 'p1'
        is_spectator = True

        info, state = gm.join_game('uuid1', player_id, player_name, is_spectator)
        game_mock.player_joins.assert_called()
        args = game_mock.player_joins.call_args.args
        self.assertEqual(args[0], player_id)
        player = args[1]
        self.assertEqual(player.name, player_name)
        self.assertEqual(player.spectator, is_spectator)
        game_mock.state.assert_called()
        game_mock.info.assert_called()
        self.assertEqual(state, "{'foo': 'bar'}")
        self.assertEqual(info, "{'fizz': 'buzz'}")

        with self.assertRaises(GameDoesNotExistError) as ex:
            gm.join_game('uuid2', 'p2', player_name, is_spectator)
        self.assertEqual(str(ex.exception), 'Game uuid2 does not exist')

    def test_leave_game(self):
        gm = GameManager()
        game_mock1 = Mock(**{'is_game_empty.return_value': False, 'state.return_value': "{'foo': 'bar'}"})
        game_mock2 = Mock(**{'is_game_empty.return_value': True, 'state.return_value': "{'bar': 'bang'}"})
        gm.games = {'uuid1': game_mock1, 'uuid2': game_mock2}

        state1 = gm.leave_game('uuid1', 'p1')
        game_mock1.player_leaves.assert_called_with('p1')
        game_mock1.state.assert_called()
        self.assertEqual(state1, "{'foo': 'bar'}")

        state2 = gm.leave_game('uuid2', 'p2')
        game_mock2.player_leaves.assert_called_with('p2')
        self.assertFalse('uuid2' in gm.games.keys())
        game_mock2.state.assert_called()
        self.assertEqual(state2, "{'bar': 'bang'}")

        with self.assertRaises(GameNotOngoingError) as ex:
            gm.leave_game('uuid3', 'p3')
        self.assertEqual(str(ex.exception), 'Game uuid3 is not ongoing')

    def test_rename_game(self):
        game_id = str(uuid.uuid4())
        name = 'PBR Pizza'
        deck = 'FIBONACCI'
        StoredGame.create(uuid=game_id, name=name, deck=deck)

        new_name = 'PBR Spaghetti'
        gm = GameManager()
        expected_info = {'name': new_name, 'deck': deck}
        game_mock = Mock(**{'info.return_value': expected_info})
        gm.games = {game_id: game_mock}

        game_info = gm.rename_game(game_id, new_name)
        game_mock.info.assert_called()
        self.assertEqual(game_info, expected_info)

        stored_game = StoredGame.get(StoredGame.uuid == uuid.UUID(game_id))
        self.assertEqual(stored_game.name, new_name)

    def test_set_player_name(self):
        gm = GameManager()
        player_mock = Mock()
        game_mock = Mock(**{'get_player.return_value': player_mock, 'state.return_value': "{'foo': 'bar'}"})
        gm.games = {'uuid1': game_mock}
        new_player_name = 'John'

        state = gm.set_player_name('uuid1', 'puuid1', new_player_name)
        game_mock.get_player.assert_called_with('puuid1')
        self.assertEqual(player_mock.name, new_player_name)
        game_mock.state.assert_called()
        self.assertEqual(state, "{'foo': 'bar'}")

        with self.assertRaises(GameNotOngoingError) as ex:
            gm.leave_game('uuid2', 'p3')
        self.assertEqual(str(ex.exception), 'Game uuid2 is not ongoing')

    def test_set_player_spectator(self):
        gm = GameManager()
        player_mock = Mock()
        game_mock = Mock(**{'get_player.return_value': player_mock, 'state.return_value': "{'foo': 'bar'}"})
        gm.games = {'uuid1': game_mock}

        state = gm.set_player_spectator('uuid1', "puuid1", True)
        game_mock.get_player.assert_called_with('puuid1')
        self.assertEqual(player_mock.spectator, True)
        player_mock.clear_hand.assert_called()
        game_mock.state.assert_called()
        self.assertEqual(state, "{'foo': 'bar'}")

        with self.assertRaises(GameNotOngoingError) as ex:
            gm.set_player_spectator('uuid2', 'p3', True)
        self.assertEqual(str(ex.exception), 'Game uuid2 is not ongoing')

    def test_pick_card(self):
        gm = GameManager()
        game_mock = Mock(**{'state.return_value': "{'foo': 'bar'}"})
        gm.games = {'uuid1': game_mock}

        state = gm.pick_card('uuid1', "puuid1", 3)
        game_mock.player_picks.assert_called_with("puuid1", 3)
        game_mock.state.assert_called()
        self.assertEqual(state, "{'foo': 'bar'}")

        with self.assertRaises(GameNotOngoingError) as ex:
            gm.pick_card('uuid2', 'p3', True)
        self.assertEqual(str(ex.exception), 'Game uuid2 is not ongoing')

    def test_reveal_cards(self):
        gm = GameManager()
        game_mock = Mock(**{'state.return_value': "{'foo': 'bar'}", 'info.return_value': "{'fizz': 'buzz'}",
                            'stories.return_value': []})
        gm.games = {'uuid1': game_mock}

        state, info = gm.reveal_cards("uuid1")
        game_mock.reveal_hands.assert_called()
        game_mock.state.assert_called()
        game_mock.info.assert_called()
        self.assertEqual(state, "{'foo': 'bar'}")
        self.assertEqual(info, "{'fizz': 'buzz'}")
        with self.assertRaises(GameNotOngoingError) as ex:
            gm.reveal_cards('uuid2')
        self.assertEqual(str(ex.exception), 'Game uuid2 is not ongoing')

    def test_end_turn(self):
        gm = GameManager()
        game_mock = Mock(**{'state.return_value': "{'foo': 'bar'}", 'info.return_value': "{'fizz': 'buzz'}"})
        gm.games = {'uuid1': game_mock}

        state, info = gm.end_turn("uuid1")
        game_mock.end_turn.assert_called()
        game_mock.state.assert_called()
        game_mock.info.assert_called()
        self.assertEqual(state, "{'foo': 'bar'}")
        self.assertEqual(info, "{'fizz': 'buzz'}")
        with self.assertRaises(GameNotOngoingError) as ex:
            gm.end_turn('uuid2')
        self.assertEqual(str(ex.exception), 'Game uuid2 is not ongoing')

    def test_reveal_records_the_story_which_can_then_be_edited_and_deleted(self):
        gm = GameManager()
        game_id = gm.create('Estimates')
        gm.join_game(game_id, 'p1', 'Alice', False)
        gm.join_game(game_id, 'p2', 'Bob', False)
        gm.pick_card(game_id, 'p1', 3)
        gm.pick_card(game_id, 'p2', 3)
        _, info = gm.reveal_cards(game_id)
        votes = [{'player': 'Alice', 'card': 3}, {'player': 'Bob', 'card': 3}]
        self.assertEqual(info['history'], [{'id': 1, 'name': '', 'ref': None, 'url': None, 'estimate': 3, 'votes': votes}])
        info = gm.update_story(game_id, 1, 'Checkout', 8)
        self.assertEqual(info['history'], [{'id': 1, 'name': 'Checkout', 'ref': None, 'url': None, 'estimate': 8,
                                            'votes': votes}])
        self.assertEqual(info['total'], 8)
        info = gm.delete_story(game_id, 1)
        self.assertEqual(info['history'], [])
        for action in (lambda: gm.update_story('unknown-game', 1, 'x'), lambda: gm.delete_story('unknown-game', 1),
                       lambda: gm.update_story(str(uuid.uuid4()), 1, 'x')):
            with self.assertRaises(GameDoesNotExistError):
                action()

    def test_stories_are_stored_and_survive_the_game_leaving_memory(self):
        gm = GameManager()
        game_id = gm.create('Stored')
        gm.join_game(game_id, 'p1', 'Alice', False)
        _, result = gm.add_to_backlog(game_id, [{'name': 'Login', 'ref': 'ABC-1', 'url': 'https://example.com/1'},
                                                {'name': 'Export'}, {'name': 'Search'}])
        self.assertEqual(result, {'added': [1, 2, 3], 'skipped': []})
        gm.pick_card(game_id, 'p1', 5)
        gm.reveal_cards(game_id)
        gm.end_turn(game_id)
        gm.move_story(game_id, 3, 1)
        gm.leave_game(game_id, 'p1')
        self.assertNotIn(game_id, gm.games)

        # A new manager, as after a restart of the server
        restarted = GameManager()
        info, _ = restarted.join_game(game_id, 'p2', 'Bob', False)
        self.assertEqual([story['name'] for story in info['backlog']], ['Search', 'Export'])
        self.assertEqual(info['history'], [{'id': 1, 'name': 'Login', 'ref': 'ABC-1', 'url': 'https://example.com/1',
                                            'estimate': 5, 'votes': [{'player': 'Alice', 'card': 5}]}])
        self.assertEqual(info['current']['name'], 'Search')
        # ids go on after the stored ones
        _, result = restarted.add_to_backlog(game_id, [{'name': 'New'}])
        self.assertEqual(result['added'], [4])

    def test_stories_of_a_game_nobody_plays_can_be_prepared(self):
        gm = GameManager()
        game_id = gm.create('Tomorrow')
        gm.games.clear()  # nobody joined, or the server restarted
        info, _ = gm.add_to_backlog(game_id, [{'name': 'Login', 'ref': 'ABC-1'}])
        self.assertEqual(info['current']['ref'], 'ABC-1')
        self.assertNotIn(game_id, gm.games, 'a game nobody plays is not kept in memory')
        self.assertEqual(len(gm.get_for_stories(game_id).get_backlog()), 1)
        info = gm.clear_backlog(game_id)
        self.assertEqual(info['backlog'], [])
        self.assertEqual(StoredStory.select().where(StoredStory.game == game_id).count(), 0)
        with self.assertRaises(GameDoesNotExistError):
            gm.get_for_stories('not-a-uuid')

    def test_a_finished_session_is_stored(self):
        gm = GameManager()
        game_id = gm.create('Done')
        gm.join_game(game_id, 'p1', 'Alice', False)
        gm.add_to_backlog(game_id, [{'name': 'Login'}])
        info, state = gm.finish(game_id)
        self.assertTrue(info['finished'])
        gm.leave_game(game_id, 'p1')

        restarted = GameManager()
        self.assertTrue(restarted.get_for_stories(game_id).is_finished())
        with self.assertRaises(GameFinishedError):
            restarted.add_to_backlog(game_id, [{'name': 'Late'}])
        self.assertEqual(StoredStory.select().where(StoredStory.game == game_id).count(), 1)

    def test_only_a_finished_game_is_deleted(self):
        gm = GameManager()
        game_id = gm.create('To delete')
        gm.join_game(game_id, 'p1', 'Alice', False)
        gm.add_to_backlog(game_id, [{'name': 'Login'}])
        gm.enable_agent_access(game_id)
        with self.assertRaises(GameNotFinishedError):
            gm.delete(game_id)
        gm.finish(game_id)
        gm.delete(game_id)
        self.assertNotIn(game_id, gm.games)
        for model, column in ((StoredStory, StoredStory.game), (RoomAgentAccess, RoomAgentAccess.game),
                              (RoomActivity, RoomActivity.game)):
            self.assertEqual(model.select().where(column == game_id).count(), 0, model)
        with self.assertRaises(GameDoesNotExistError):
            gm.get_for_stories(game_id)

    def test_the_column_of_the_end_of_the_session_is_added_to_an_old_database(self):
        old_db = SqliteDatabase(':memory:')
        old_db.execute_sql('CREATE TABLE storedgame (uuid TEXT PRIMARY KEY, name VARCHAR(255), deck VARCHAR(255))')
        old_db.execute_sql("INSERT INTO storedgame VALUES ('5f0b8a6e3c1e4b8e9d550c5f7f2d0a11', 'Old', 'FIBONACCI')")
        current_db = database_proxy.obj
        database_proxy.initialize(old_db)
        try:
            create_tables()
            self.assertIn('finished_at', {column.name for column in old_db.get_columns('storedgame')})
            self.assertFalse(GameManager().get_for_stories('5f0b8a6e-3c1e-4b8e-9d55-0c5f7f2d0a11').is_finished())
            create_tables()  # nothing to add anymore
        finally:
            database_proxy.initialize(current_db)

    def test_changing_the_deck_clears_the_stored_estimates_but_not_the_backlog(self):
        gm = GameManager()
        game_id = gm.create('Deck')
        gm.join_game(game_id, 'p1', 'Alice', False)
        gm.add_to_backlog(game_id, [{'name': 'A'}, {'name': 'B'}])
        gm.pick_card(game_id, 'p1', 5)
        gm.reveal_cards(game_id)
        gm.set_deck(game_id, 'POWERS')
        stored = GameManager().get_for_stories(game_id)
        self.assertEqual(stored.get_history(), [])
        self.assertEqual([story['name'] for story in stored.get_backlog()], ['B'])

    def age(self, game_id, days):
        """Pretends that the game was last opened `days` ago"""
        RoomActivity.update(last_opened_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)) \
            .where(RoomActivity.game == game_id).execute()

    def test_forgotten_games_are_deleted_with_their_stories(self):
        gm = GameManager()
        gm.retention = timedelta(days=14)
        old = gm.create('Old')
        gm.add_to_backlog(old, [{'name': 'A'}])
        gm.enable_agent_access(old)
        recent = gm.create('Recent')
        playing = gm.create('Playing')
        gm.join_game(playing, 'p1', 'Alice', False)
        gm.games.pop(old)
        gm.games.pop(recent)
        self.age(old, 15)
        self.age(recent, 13)
        self.age(playing, 30)  # somebody plays for weeks without leaving: never delete a game being played

        self.assertGreaterEqual(gm.cleanup(), 1)
        with self.assertRaises(GameDoesNotExistError):
            gm.get_for_stories(old)
        for model, field in ((StoredStory, StoredStory.game), (RoomAgentAccess, RoomAgentAccess.game),
                             (RoomActivity, RoomActivity.game)):
            self.assertEqual(model.select().where(field == old).count(), 0, model.__name__)
        self.assertEqual(gm.get_for_stories(recent).name, 'Recent')
        self.assertEqual(gm.get_for_stories(playing).name, 'Playing')

    def test_opening_a_game_keeps_it(self):
        gm = GameManager()
        gm.retention = timedelta(days=14)
        joined = gm.create('Joined')
        used_by_agent = gm.create('Agent')
        _, key = gm.enable_agent_access(used_by_agent)
        gm.games.clear()
        for game_id in (joined, used_by_agent):
            self.age(game_id, 20)
        gm.join_game(joined, 'p1', 'Alice', False)
        gm.leave_game(joined, 'p1')
        gm.authorize_agent(used_by_agent, key)
        self.assertEqual(gm.cleanup(), 0)
        self.assertEqual({gm.get_for_stories(g).name for g in (joined, used_by_agent)}, {'Joined', 'Agent'})

    def test_games_from_before_the_activity_get_the_whole_delay(self):
        game_id = str(uuid.uuid4())
        StoredGame.create(uuid=game_id, name='Legacy', deck='FIBONACCI')
        gm = GameManager()
        gm.retention = timedelta(days=14)
        gm.cleanup()
        self.assertEqual(gm.get_for_stories(game_id).name, 'Legacy')
        self.age(game_id, 15)
        gm.cleanup()
        with self.assertRaises(GameDoesNotExistError):
            gm.get_for_stories(game_id)

    def test_cleanup_runs_at_most_once_an_hour_and_can_be_turned_off(self):
        gm = GameManager()
        self.assertEqual(gm.cleanup_if_due(), 0, 'no retention: games are kept forever')
        gm.retention = timedelta(days=14)
        old = gm.create('Old')  # creating a game runs the cleanup once
        gm.games.pop(old)
        self.age(old, 15)
        self.assertEqual(gm.cleanup_if_due(), 0, 'it already ran less than an hour ago')
        self.assertGreaterEqual(gm.cleanup(), 1)
        with self.assertRaises(GameDoesNotExistError):
            gm.get_for_stories(old)


if __name__ == '__main__':
    unittest.main()
