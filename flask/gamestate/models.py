from peewee import Model, UUIDField, CharField, Proxy, IntegerField, FloatField, TextField, AutoField, DateTimeField
from playhouse.migrate import SchemaMigrator, migrate

database_proxy = Proxy()


class StoredGame(Model):
    uuid = UUIDField(primary_key=True)
    name = CharField()
    deck = CharField()
    # When the players finished the session: its stories cannot change anymore
    finished_at = DateTimeField(null=True)

    class Meta:
        database = database_proxy


class StoredStory(Model):
    """A story of a game: waiting in the backlog ('queued') or already estimated ('estimated')"""
    pk = AutoField()
    game = CharField(index=True)  # StoredGame.uuid, as a string
    story_id = IntegerField()  # the id shown to the clients, unique in a game
    status = CharField()
    position = IntegerField()  # order in the backlog, or in the list of estimated stories
    name = CharField(default='')
    ref = CharField(null=True)  # key of the issue in a tracker, such as ABC-123
    url = CharField(null=True)
    estimate = FloatField(null=True)
    votes = TextField(null=True)  # JSON: [{'player': str, 'card': number}]

    class Meta:
        database = database_proxy


class RoomAgentAccess(Model):
    """A game whose players let AI agents in, through the MCP server, with the key of its agent link.

    The key is kept as is, not hashed: every player of the game may show the agent link again. It is not a secret
    from the players, but it keeps the link of the game from giving access to agents, and it can be revoked.
    """
    game = CharField(primary_key=True)  # StoredGame.uuid, as a string
    key = CharField(unique=True)
    created_at = DateTimeField()
    last_used_at = DateTimeField(null=True)

    class Meta:
        database = database_proxy


class RoomActivity(Model):
    """When a game was last opened (created, joined by a player or used by an AI agent), to delete forgotten games"""
    game = CharField(primary_key=True)  # StoredGame.uuid, as a string
    last_opened_at = DateTimeField()

    class Meta:
        database = database_proxy


def create_tables():
    database_proxy.create_tables([StoredGame, StoredStory, RoomAgentAccess, RoomActivity], safe=True)
    # Columns added after the first release: create_tables() does not add them to an existing table
    columns = {column.name for column in database_proxy.get_columns(StoredGame._meta.table_name)}
    if 'finished_at' not in columns:
        migrate(SchemaMigrator.from_database(database_proxy.obj).add_column(
            StoredGame._meta.table_name, 'finished_at', StoredGame.finished_at))
