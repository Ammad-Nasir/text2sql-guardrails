import os
import time
from typing import Dict, List, Any, Tuple
from sqlalchemy import (
    create_engine, event, text, MetaData, Table, Column,
    Integer, String, Float, DateTime, ForeignKey, Numeric
)
from sqlalchemy.engine import Engine
from backend.config import settings

# Metadata definition for Chinook
metadata = MetaData()

artists = Table(
    "artists", metadata,
    Column("artist_id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(120), nullable=False)
)

albums = Table(
    "albums", metadata,
    Column("album_id", Integer, primary_key=True, autoincrement=True),
    Column("title", String(160), nullable=False),
    Column("artist_id", Integer, ForeignKey("artists.artist_id"), nullable=False)
)

genres = Table(
    "genres", metadata,
    Column("genre_id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(120))
)

media_types = Table(
    "media_types", metadata,
    Column("media_type_id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(120))
)

tracks = Table(
    "tracks", metadata,
    Column("track_id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(200), nullable=False),
    Column("album_id", Integer, ForeignKey("albums.album_id")),
    Column("media_type_id", Integer, ForeignKey("media_types.media_type_id"), nullable=False),
    Column("genre_id", Integer, ForeignKey("genres.genre_id")),
    Column("composer", String(220)),
    Column("milliseconds", Integer, nullable=False),
    Column("bytes", Integer),
    Column("unit_price", Float, nullable=False)
)

employees = Table(
    "employees", metadata,
    Column("employee_id", Integer, primary_key=True, autoincrement=True),
    Column("last_name", String(20), nullable=False),
    Column("first_name", String(20), nullable=False),
    Column("title", String(30)),
    Column("reports_to", Integer, ForeignKey("employees.employee_id")),
    Column("birth_date", String(30)),
    Column("hire_date", String(30)),
    Column("address", String(70)),
    Column("city", String(40)),
    Column("state", String(40)),
    Column("country", String(40)),
    Column("postal_code", String(10)),
    Column("phone", String(24)),
    Column("email", String(60))
)

customers = Table(
    "customers", metadata,
    Column("customer_id", Integer, primary_key=True, autoincrement=True),
    Column("first_name", String(40), nullable=False),
    Column("last_name", String(20), nullable=False),
    Column("company", String(80)),
    Column("address", String(70)),
    Column("city", String(40)),
    Column("state", String(40)),
    Column("country", String(40)),
    Column("postal_code", String(10)),
    Column("phone", String(24)),
    Column("email", String(60), nullable=False),
    Column("support_rep_id", Integer, ForeignKey("employees.employee_id"))
)

invoices = Table(
    "invoices", metadata,
    Column("invoice_id", Integer, primary_key=True, autoincrement=True),
    Column("customer_id", Integer, ForeignKey("customers.customer_id"), nullable=False),
    Column("invoice_date", String(30), nullable=False),
    Column("billing_address", String(70)),
    Column("billing_city", String(40)),
    Column("billing_state", String(40)),
    Column("billing_country", String(40)),
    Column("billing_postal_code", String(10)),
    Column("total", Float, nullable=False)
)

invoice_lines = Table(
    "invoice_lines", metadata,
    Column("invoice_line_id", Integer, primary_key=True, autoincrement=True),
    Column("invoice_id", Integer, ForeignKey("invoices.invoice_id"), nullable=False),
    Column("track_id", Integer, ForeignKey("tracks.track_id"), nullable=False),
    Column("unit_price", Float, nullable=False),
    Column("quantity", Integer, nullable=False)
)

playlists = Table(
    "playlists", metadata,
    Column("playlist_id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(120))
)

playlist_track = Table(
    "playlist_track", metadata,
    Column("playlist_id", Integer, ForeignKey("playlists.playlist_id"), primary_key=True),
    Column("track_id", Integer, ForeignKey("tracks.track_id"), primary_key=True)
)


class DatabaseManager:
    """
    Manages primary RW engine and strictly isolated Read-Only Sandbox engine.
    Ensures that queries executed by user / LLM only go to the Sandbox engine.
    """
    def __init__(self):
        self.rw_engine: Engine = None
        self.ro_engine: Engine = None
        self.db_type: str = "sqlite"
        self._init_engines()
        self._ensure_database_seeded()

    def _init_engines(self):
        url = settings.DATABASE_URL
        if url.startswith("postgres"):
            self.db_type = "postgres"
            self.rw_engine = create_engine(url, pool_pre_ping=True)
            ro_url = settings.DATABASE_RO_URL or url
            self.ro_engine = create_engine(ro_url, pool_pre_ping=True)
            
            # Enforce read-only mode and statement timeout at session level on sandbox engine
            @event.listens_for(self.ro_engine, "connect")
            def set_pg_readonly(dbapi_connection, connection_record):
                with dbapi_connection.cursor() as cursor:
                    # Set session to read-only transaction
                    cursor.execute("SET default_transaction_read_only = ON;")
                    timeout_ms = int(settings.QUERY_TIMEOUT_SECONDS * 1000)
                    cursor.execute(f"SET statement_timeout = {timeout_ms};")
        else:
            self.db_type = "sqlite"
            db_path = url.replace("sqlite:///", "").split("?")[0]
            # Ensure folder exists
            os.makedirs(os.path.dirname(os.path.abspath(db_path)) if os.path.dirname(db_path) else ".", exist_ok=True)
            self.rw_engine = create_engine(f"sqlite:///{db_path}")

            # Read-only engine uses URI mode=ro and PRAGMA query_only
            abs_path = os.path.abspath(db_path).replace("\\", "/")
            ro_url = f"sqlite:///file:{abs_path}?mode=ro&uri=true"
            self.ro_engine = create_engine(ro_url)

            @event.listens_for(self.ro_engine, "connect")
            def set_sqlite_readonly(dbapi_connection, connection_record):
                cursor = dbapi_connection.cursor()
                cursor.execute("PRAGMA query_only = ON;")
                cursor.close()

    def _ensure_database_seeded(self):
        """Create tables and seed initial records if empty."""
        metadata.create_all(self.rw_engine)
        with self.rw_engine.connect() as conn:
            result = conn.execute(text("SELECT count(*) FROM artists")).scalar()
            if result == 0:
                self._seed_data(conn)
                conn.commit()

    def _seed_data(self, conn):
        """Seeds rich dataset across all 11 tables."""
        # Artists
        artist_data = [
            {"artist_id": 1, "name": "AC/DC"},
            {"artist_id": 2, "name": "Accept"},
            {"artist_id": 3, "name": "Aerosmith"},
            {"artist_id": 4, "name": "Alanis Morissette"},
            {"artist_id": 5, "name": "Alice In Chains"},
            {"artist_id": 6, "name": "Antônio Carlos Jobim"},
            {"artist_id": 7, "name": "Apocalyptica"},
            {"artist_id": 8, "name": "Audioslave"},
            {"artist_id": 9, "name": "BackBeat"},
            {"artist_id": 10, "name": "Billy Cobham"},
            {"artist_id": 11, "name": "Black Label Society"},
            {"artist_id": 12, "name": "Black Sabbath"},
            {"artist_id": 13, "name": "Body Count"},
            {"artist_id": 14, "name": "Bruce Dickinson"},
            {"artist_id": 15, "name": "Buddy Guy"},
            {"artist_id": 16, "name": "Caetano Veloso"},
            {"artist_id": 17, "name": "Chico Buarque"},
            {"artist_id": 18, "name": "Chico Science & Nação Zumbi"},
            {"artist_id": 19, "name": "Cidade Negra"},
            {"artist_id": 20, "name": "Cláudio Zoli"},
            {"artist_id": 21, "name": "Various Artists"},
            {"artist_id": 22, "name": "Led Zeppelin"},
            {"artist_id": 23, "name": "Deep Purple"},
            {"artist_id": 24, "name": "Iron Maiden"},
            {"artist_id": 25, "name": "Queen"},
            {"artist_id": 26, "name": "Metallica"},
            {"artist_id": 27, "name": "U2"},
            {"artist_id": 28, "name": "Miles Davis"},
            {"artist_id": 29, "name": "John Coltrane"},
            {"artist_id": 30, "name": "Bob Marley & The Wailers"}
        ]
        conn.execute(artists.insert(), artist_data)

        # Genres
        genre_data = [
            {"genre_id": 1, "name": "Rock"},
            {"genre_id": 2, "name": "Jazz"},
            {"genre_id": 3, "name": "Metal"},
            {"genre_id": 4, "name": "Alternative & Punk"},
            {"genre_id": 5, "name": "Rock And Roll"},
            {"genre_id": 6, "name": "Blues"},
            {"genre_id": 7, "name": "Latin"},
            {"genre_id": 8, "name": "Reggae"},
            {"genre_id": 9, "name": "Pop"},
            {"genre_id": 10, "name": "Soundtrack"},
            {"genre_id": 11, "name": "Bossa Nova"},
            {"genre_id": 12, "name": "Classical"}
        ]
        conn.execute(genres.insert(), genre_data)

        # Media Types
        media_data = [
            {"media_type_id": 1, "name": "MPEG audio file"},
            {"media_type_id": 2, "name": "Protected AAC audio file"},
            {"media_type_id": 3, "name": "Protected MPEG-4 video file"},
            {"media_type_id": 4, "name": "Purchased AAC audio file"},
            {"media_type_id": 5, "name": "AAC audio file"}
        ]
        conn.execute(media_types.insert(), media_data)

        # Albums
        album_data = [
            {"album_id": 1, "title": "For Those About To Rock We Salute You", "artist_id": 1},
            {"album_id": 2, "title": "Balls to the Wall", "artist_id": 2},
            {"album_id": 3, "title": "Restless and Wild", "artist_id": 2},
            {"album_id": 4, "title": "Let There Be Rock", "artist_id": 1},
            {"album_id": 5, "title": "Big Ones", "artist_id": 3},
            {"album_id": 6, "title": "Jagged Little Pill", "artist_id": 4},
            {"album_id": 7, "title": "Facelift", "artist_id": 5},
            {"album_id": 8, "title": "Warner 25 Anos", "artist_id": 6},
            {"album_id": 9, "title": "Plays Metallica By Four Cellos", "artist_id": 7},
            {"album_id": 10, "title": "Audioslave", "artist_id": 8},
            {"album_id": 11, "title": "Out of Exile", "artist_id": 8},
            {"album_id": 12, "title": "BackBeat Soundtrack", "artist_id": 9},
            {"album_id": 13, "title": "The Spectrum", "artist_id": 10},
            {"album_id": 14, "title": "Led Zeppelin I", "artist_id": 22},
            {"album_id": 15, "title": "Led Zeppelin II", "artist_id": 22},
            {"album_id": 16, "title": "Led Zeppelin IV", "artist_id": 22},
            {"album_id": 17, "title": "Machine Head", "artist_id": 23},
            {"album_id": 18, "title": "The Number of the Beast", "artist_id": 24},
            {"album_id": 19, "title": "Powerslave", "artist_id": 24},
            {"album_id": 20, "title": "A Night at the Opera", "artist_id": 25},
            {"album_id": 21, "title": "Master of Puppets", "artist_id": 26},
            {"album_id": 22, "title": "The Joshua Tree", "artist_id": 27},
            {"album_id": 23, "title": "Kind of Blue", "artist_id": 28},
            {"album_id": 24, "title": "Blue Train", "artist_id": 29},
            {"album_id": 25, "title": "Legend", "artist_id": 30}
        ]
        conn.execute(albums.insert(), album_data)

        # Tracks
        track_data = [
            {"track_id": 1, "name": "For Those About To Rock (We Salute You)", "album_id": 1, "media_type_id": 1, "genre_id": 1, "composer": "Angus Young, Malcolm Young, Brian Johnson", "milliseconds": 343719, "bytes": 11170334, "unit_price": 0.99},
            {"track_id": 2, "name": "Balls to the Wall", "album_id": 2, "media_type_id": 2, "genre_id": 3, "composer": "U. Dirkschneider, W. Hoffmann, H. Frank", "milliseconds": 342562, "bytes": 5510424, "unit_price": 0.99},
            {"track_id": 3, "name": "Fast As a Shark", "album_id": 3, "media_type_id": 2, "genre_id": 3, "composer": "F. Baltes, S. Kaufman, U. Dirkscneider", "milliseconds": 230619, "bytes": 3990994, "unit_price": 0.99},
            {"track_id": 4, "name": "Restless and Wild", "album_id": 3, "media_type_id": 2, "genre_id": 3, "composer": "F. Baltes, R.A. Smith-Diesel, S. Kaufman", "milliseconds": 252051, "bytes": 4331779, "unit_price": 0.99},
            {"track_id": 5, "name": "Go Down", "album_id": 4, "media_type_id": 1, "genre_id": 1, "composer": "A. Young, M. Young, B. Scott", "milliseconds": 331180, "bytes": 10847611, "unit_price": 0.99},
            {"track_id": 6, "name": "Dog Eat Dog", "album_id": 4, "media_type_id": 1, "genre_id": 1, "composer": "A. Young, M. Young, B. Scott", "milliseconds": 215196, "bytes": 7032162, "unit_price": 0.99},
            {"track_id": 7, "name": "Let There Be Rock", "album_id": 4, "media_type_id": 1, "genre_id": 1, "composer": "A. Young, M. Young, B. Scott", "milliseconds": 366654, "bytes": 12021261, "unit_price": 0.99},
            {"track_id": 8, "name": "Bad Luck Blue Eyes Goodbye", "album_id": 4, "media_type_id": 1, "genre_id": 1, "composer": "A. Young, M. Young, B. Scott", "milliseconds": 387877, "bytes": 12690022, "unit_price": 0.99},
            {"track_id": 9, "name": "Overdose", "album_id": 4, "media_type_id": 1, "genre_id": 1, "composer": "A. Young, M. Young, B. Scott", "milliseconds": 369319, "bytes": 12066294, "unit_price": 0.99},
            {"track_id": 10, "name": "Hell Ain't A Bad Place To Be", "album_id": 4, "media_type_id": 1, "genre_id": 1, "composer": "A. Young, M. Young, B. Scott", "milliseconds": 254380, "bytes": 8331286, "unit_price": 0.99},
            {"track_id": 11, "name": "Walk On Water", "album_id": 5, "media_type_id": 1, "genre_id": 1, "composer": "Steven Tyler, Joe Perry, Jack Blades", "milliseconds": 295680, "bytes": 9719579, "unit_price": 0.99},
            {"track_id": 12, "name": "Love In An Elevator", "album_id": 5, "media_type_id": 1, "genre_id": 1, "composer": "Steven Tyler, Joe Perry", "milliseconds": 338181, "bytes": 11052164, "unit_price": 0.99},
            {"track_id": 13, "name": "Rag Doll", "album_id": 5, "media_type_id": 1, "genre_id": 1, "composer": "Steven Tyler, Joe Perry, Jim Vallance, Holly Knight", "milliseconds": 264698, "bytes": 8675345, "unit_price": 0.99},
            {"track_id": 14, "name": "What It Takes", "album_id": 5, "media_type_id": 1, "genre_id": 1, "composer": "Steven Tyler, Joe Perry, Desmond Child", "milliseconds": 311118, "bytes": 10144730, "unit_price": 0.99},
            {"track_id": 15, "name": "Dude (Looks Like A Lady)", "album_id": 5, "media_type_id": 1, "genre_id": 1, "composer": "Steven Tyler, Joe Perry, Desmond Child", "milliseconds": 264855, "bytes": 8679945, "unit_price": 0.99},
            {"track_id": 16, "name": "All I Really Want", "album_id": 6, "media_type_id": 1, "genre_id": 1, "composer": "Alanis Morissette & Glen Ballard", "milliseconds": 284891, "bytes": 9375576, "unit_price": 0.99},
            {"track_id": 17, "name": "You Oughta Know", "album_id": 6, "media_type_id": 1, "genre_id": 1, "composer": "Alanis Morissette & Glen Ballard", "milliseconds": 249234, "bytes": 8196916, "unit_price": 0.99},
            {"track_id": 18, "name": "Ironic", "album_id": 6, "media_type_id": 1, "genre_id": 1, "composer": "Alanis Morissette & Glen Ballard", "milliseconds": 229825, "bytes": 7598842, "unit_price": 0.99},
            {"track_id": 19, "name": "Hand In My Pocket", "album_id": 6, "media_type_id": 1, "genre_id": 1, "composer": "Alanis Morissette & Glen Ballard", "milliseconds": 221570, "bytes": 7224246, "unit_price": 0.99},
            {"track_id": 20, "name": "We Die Young", "album_id": 7, "media_type_id": 1, "genre_id": 3, "composer": "Jerry Cantrell", "milliseconds": 152084, "bytes": 4925362, "unit_price": 0.99},
            {"track_id": 21, "name": "Man In The Box", "album_id": 7, "media_type_id": 1, "genre_id": 3, "composer": "Jerry Cantrell, Layne Staley", "milliseconds": 286641, "bytes": 9310272, "unit_price": 0.99},
            {"track_id": 22, "name": "Cochise", "album_id": 10, "media_type_id": 1, "genre_id": 1, "composer": "Audioslave/Chris Cornell", "milliseconds": 222380, "bytes": 5339931, "unit_price": 0.99},
            {"track_id": 23, "name": "Show Me How to Live", "album_id": 10, "media_type_id": 1, "genre_id": 1, "composer": "Audioslave/Chris Cornell", "milliseconds": 277890, "bytes": 6670176, "unit_price": 0.99},
            {"track_id": 24, "name": "Like a Stone", "album_id": 10, "media_type_id": 1, "genre_id": 1, "composer": "Audioslave/Chris Cornell", "milliseconds": 294034, "bytes": 7054165, "unit_price": 0.99},
            {"track_id": 25, "name": "Dazed and Confused", "album_id": 14, "media_type_id": 1, "genre_id": 1, "composer": "Jimmy Page", "milliseconds": 388127, "bytes": 12658933, "unit_price": 0.99},
            {"track_id": 26, "name": "Whole Lotta Love", "album_id": 15, "media_type_id": 1, "genre_id": 1, "composer": "Jimmy Page, Robert Plant, John Paul Jones, John Bonham", "milliseconds": 333897, "bytes": 10893892, "unit_price": 0.99},
            {"track_id": 27, "name": "Stairway to Heaven", "album_id": 16, "media_type_id": 1, "genre_id": 1, "composer": "Jimmy Page, Robert Plant", "milliseconds": 482873, "bytes": 15729482, "unit_price": 0.99},
            {"track_id": 28, "name": "Smoke on the Water", "album_id": 17, "media_type_id": 1, "genre_id": 1, "composer": "Ritchie Blackmore, Ian Gillan, Roger Glover, Jon Lord, Ian Paice", "milliseconds": 340793, "bytes": 11116244, "unit_price": 0.99},
            {"track_id": 29, "name": "The Number of the Beast", "album_id": 18, "media_type_id": 1, "genre_id": 3, "composer": "Steve Harris", "milliseconds": 292858, "bytes": 9568392, "unit_price": 0.99},
            {"track_id": 30, "name": "Run to the Hills", "album_id": 18, "media_type_id": 1, "genre_id": 3, "composer": "Steve Harris", "milliseconds": 234057, "bytes": 7654382, "unit_price": 0.99},
            {"track_id": 31, "name": "Aces High", "album_id": 19, "media_type_id": 1, "genre_id": 3, "composer": "Steve Harris", "milliseconds": 271777, "bytes": 8887621, "unit_price": 0.99},
            {"track_id": 32, "name": "Bohemian Rhapsody", "album_id": 20, "media_type_id": 1, "genre_id": 1, "composer": "Freddie Mercury", "milliseconds": 354320, "bytes": 11578324, "unit_price": 0.99},
            {"track_id": 33, "name": "Master of Puppets", "album_id": 21, "media_type_id": 1, "genre_id": 3, "composer": "James Hetfield, Lars Ulrich, Cliff Burton, Kirk Hammett", "milliseconds": 515239, "bytes": 16827392, "unit_price": 0.99},
            {"track_id": 34, "name": "With or Without You", "album_id": 22, "media_type_id": 1, "genre_id": 1, "composer": "Bono, The Edge, Adam Clayton, Larry Mullen", "milliseconds": 296000, "bytes": 9673412, "unit_price": 0.99},
            {"track_id": 35, "name": "So What", "album_id": 23, "media_type_id": 1, "genre_id": 2, "composer": "Miles Davis", "milliseconds": 562000, "bytes": 18362541, "unit_price": 0.99},
            {"track_id": 36, "name": "Blue Train", "album_id": 24, "media_type_id": 1, "genre_id": 2, "composer": "John Coltrane", "milliseconds": 643000, "bytes": 21019284, "unit_price": 0.99},
            {"track_id": 37, "name": "No Woman, No Cry", "album_id": 25, "media_type_id": 1, "genre_id": 8, "composer": "Vincent Ford", "milliseconds": 427000, "bytes": 13950284, "unit_price": 0.99},
            {"track_id": 38, "name": "Three Little Birds", "album_id": 25, "media_type_id": 1, "genre_id": 8, "composer": "Bob Marley", "milliseconds": 180000, "bytes": 5890214, "unit_price": 0.99}
        ]
        conn.execute(tracks.insert(), track_data)

        # Employees
        employee_data = [
            {"employee_id": 1, "last_name": "Adams", "first_name": "Andrew", "title": "General Manager", "reports_to": None, "birth_date": "1962-02-18", "hire_date": "2016-08-14", "address": "11120 Jasper Ave NW", "city": "Edmonton", "state": "AB", "country": "Canada", "postal_code": "T5K 2N1", "phone": "+1 (780) 428-9482", "email": "andrew@chinookcorp.com"},
            {"employee_id": 2, "last_name": "Edwards", "first_name": "Nancy", "title": "Sales Manager", "reports_to": 1, "birth_date": "1958-12-08", "hire_date": "2016-05-01", "address": "825 8 Ave SW", "city": "Calgary", "state": "AB", "country": "Canada", "postal_code": "T2P 2T3", "phone": "+1 (403) 262-3443", "email": "nancy@chinookcorp.com"},
            {"employee_id": 3, "last_name": "Peacock", "first_name": "Jane", "title": "Sales Support Agent", "reports_to": 2, "birth_date": "1973-08-29", "hire_date": "2017-04-01", "address": "1111 6 Ave SW", "city": "Calgary", "state": "AB", "country": "Canada", "postal_code": "T2P 5M5", "phone": "+1 (403) 262-3443", "email": "jane@chinookcorp.com"},
            {"employee_id": 4, "last_name": "Park", "first_name": "Margaret", "title": "Sales Support Agent", "reports_to": 2, "birth_date": "1947-09-19", "hire_date": "2017-05-03", "address": "683 10 Street SW", "city": "Calgary", "state": "AB", "country": "Canada", "postal_code": "T2P 5G3", "phone": "+1 (403) 263-4423", "email": "margaret@chinookcorp.com"},
            {"employee_id": 5, "last_name": "Johnson", "first_name": "Steve", "title": "Sales Support Agent", "reports_to": 2, "birth_date": "1965-03-03", "hire_date": "2017-10-17", "address": "7727B 41 Ave", "city": "Calgary", "state": "AB", "country": "Canada", "postal_code": "T3B 1Y7", "phone": "+1 (403) 246-9887", "email": "steve@chinookcorp.com"}
        ]
        conn.execute(employees.insert(), employee_data)

        # Customers
        customer_data = [
            {"customer_id": 1, "first_name": "Luís", "last_name": "Gonçalves", "company": "Embraer - Empresa Brasileira de Aeronáutica S.A.", "address": "Av. Brigadeiro Faria Lima, 2170", "city": "São José dos Campos", "state": "SP", "country": "Brazil", "postal_code": "12227-000", "phone": "+55 (12) 3923-5555", "email": "luisg@embraer.com.br", "support_rep_id": 3},
            {"customer_id": 2, "first_name": "Leonie", "last_name": "Köhler", "company": None, "address": "Theodor-Heuss-Straße 34", "city": "Stuttgart", "state": None, "country": "Germany", "postal_code": "70174", "phone": "+49 0711 2842222", "email": "leonekohler@surfeu.de", "support_rep_id": 5},
            {"customer_id": 3, "first_name": "François", "last_name": "Tremblay", "company": None, "address": "1498 rue Bélanger", "city": "Montréal", "state": "QC", "country": "Canada", "postal_code": "H2G 1A7", "phone": "+1 (514) 721-4711", "email": "ftremblay@gmail.com", "support_rep_id": 3},
            {"customer_id": 4, "first_name": "Bjørn", "last_name": "Hansen", "company": None, "address": "Ullevålsveien 14", "city": "Oslo", "state": None, "country": "Norway", "postal_code": "0171", "phone": "+47 22 12 13 14", "email": "bjorn.hansen@yahoo.no", "support_rep_id": 4},
            {"customer_id": 5, "first_name": "František", "last_name": "Wichterlová", "company": "JetBrains s.r.o.", "address": "Klanova 9/506", "city": "Prague", "state": None, "country": "Czech Republic", "postal_code": "14700", "phone": "+420 2 4172 5555", "email": "frantisekw@jetbrains.com", "support_rep_id": 4},
            {"customer_id": 6, "first_name": "Helena", "last_name": "Holý", "company": None, "address": "Rilská 3174/6", "city": "Prague", "state": None, "country": "Czech Republic", "postal_code": "14300", "phone": "+420 2 4177 0449", "email": "hholy@gmail.com", "support_rep_id": 5},
            {"customer_id": 7, "first_name": "Astrid", "last_name": "Gruber", "company": None, "address": "Rotenturmstraße 4, 1010 Innere Stadt", "city": "Vienne", "state": None, "country": "Austria", "postal_code": "1010", "phone": "+43 01 5134477", "email": "astrid.gruber@apple.at", "support_rep_id": 5},
            {"customer_id": 8, "first_name": "Daan", "last_name": "Peeters", "company": None, "address": "Grétrystraat 63", "city": "Brussels", "state": None, "country": "Belgium", "postal_code": "1000", "phone": "+32 02 219 03 62", "email": "daan_peeters@apple.be", "support_rep_id": 4},
            {"customer_id": 9, "first_name": "Kara", "last_name": "Nielsen", "company": None, "address": "Sønder Boulevard 51", "city": "Copenhagen", "state": None, "country": "Denmark", "postal_code": "1720", "phone": "+453 3332 4729", "email": "kara.nielsen@jubii.dk", "support_rep_id": 4},
            {"customer_id": 10, "first_name": "Eduardo", "last_name": "Martins", "company": "Woodstock Discos", "address": "Rua Dr. Falcão Filho, 155", "city": "São Paulo", "state": "SP", "country": "Brazil", "postal_code": "01007-010", "phone": "+55 (11) 3033-5446", "email": "eduardo@woodstock.com.br", "support_rep_id": 4},
            {"customer_id": 11, "first_name": "Alexandre", "last_name": "Rocha", "company": "Banco do Brasil S.A.", "address": "Av. Paulista, 2022", "city": "São Paulo", "state": "SP", "country": "Brazil", "postal_code": "01310-200", "phone": "+55 (11) 3055-3278", "email": "alero@uol.com.br", "support_rep_id": 5},
            {"customer_id": 12, "first_name": "Roberto", "last_name": "Almeida", "company": "Riotur", "address": "Praça Pio X, 119", "city": "Rio de Janeiro", "state": "RJ", "country": "Brazil", "postal_code": "20040-020", "phone": "+55 (21) 2271-7000", "email": "roberto.almeida@riotur.gov.br", "support_rep_id": 3},
            {"customer_id": 13, "first_name": "Fernanda", "last_name": "Ramos", "company": None, "address": "QOS 3 Lote2 Bloco J", "city": "Brasília", "state": "DF", "country": "Brazil", "postal_code": "70390-074", "phone": "+55 (61) 3363-5544", "email": "ferramosa@uol.com.br", "support_rep_id": 4},
            {"customer_id": 14, "first_name": "Mark", "last_name": "Philips", "company": "Telus", "address": "8210 111 ST NW", "city": "Edmonton", "state": "AB", "country": "Canada", "postal_code": "T6G 2C7", "phone": "+1 (780) 434-4554", "email": "mphilips12@shaw.ca", "support_rep_id": 5},
            {"customer_id": 15, "first_name": "Jennifer", "last_name": "Peterson", "company": "Rogers Cable", "address": "700 W Pender Street", "city": "Vancouver", "state": "BC", "country": "Canada", "postal_code": "V6C 1G8", "phone": "+1 (604) 626-4422", "email": "jenniferp@rogers.ca", "support_rep_id": 3},
            {"customer_id": 16, "first_name": "Frank", "last_name": "Harris", "company": "Google Inc.", "address": "1600 Amphitheatre Parkway", "city": "Mountain View", "state": "CA", "country": "USA", "postal_code": "94043-1351", "phone": "+1 (650) 253-0000", "email": "fharris@google.com", "support_rep_id": 3},
            {"customer_id": 17, "first_name": "Jack", "last_name": "Smith", "company": "Microsoft Corporation", "address": "1 Microsoft Way", "city": "Redmond", "state": "WA", "country": "USA", "postal_code": "98052-8300", "phone": "+1 (425) 882-8080", "email": "jacksmith@microsoft.com", "support_rep_id": 4},
            {"customer_id": 18, "first_name": "Michelle", "last_name": "Brooks", "company": None, "address": "627 Broadway", "city": "New York", "state": "NY", "country": "USA", "postal_code": "10012-2612", "phone": "+1 (212) 221-3546", "email": "michelleb@aol.com", "support_rep_id": 3},
            {"customer_id": 19, "first_name": "Tim", "last_name": "Goyer", "company": "Apple Inc.", "address": "1 Infinite Loop", "city": "Cupertino", "state": "CA", "country": "USA", "postal_code": "95014", "phone": "+1 (408) 996-1010", "email": "tgoyer@apple.com", "support_rep_id": 3},
            {"customer_id": 20, "first_name": "Dan", "last_name": "Miller", "company": None, "address": "541 Del Medio Ave", "city": "Mountain View", "state": "CA", "country": "USA", "postal_code": "94040-111", "phone": "+1 (650) 644-3358", "email": "dmiller@comcast.net", "support_rep_id": 4}
        ]
        conn.execute(customers.insert(), customer_data)

        # Invoices
        invoice_data = [
            {"invoice_id": 1, "customer_id": 2, "invoice_date": "2021-01-01", "billing_address": "Theodor-Heuss-Straße 34", "billing_city": "Stuttgart", "billing_state": None, "billing_country": "Germany", "billing_postal_code": "70174", "total": 1.98},
            {"invoice_id": 2, "customer_id": 4, "invoice_date": "2021-01-02", "billing_address": "Ullevålsveien 14", "billing_city": "Oslo", "billing_state": None, "billing_country": "Norway", "billing_postal_code": "0171", "total": 3.96},
            {"invoice_id": 3, "customer_id": 8, "invoice_date": "2021-01-03", "billing_address": "Grétrystraat 63", "billing_city": "Brussels", "billing_state": None, "billing_country": "Belgium", "billing_postal_code": "1000", "total": 5.94},
            {"invoice_id": 4, "customer_id": 14, "invoice_date": "2021-01-06", "billing_address": "8210 111 ST NW", "billing_city": "Edmonton", "billing_state": "AB", "billing_country": "Canada", "billing_postal_code": "T6G 2C7", "total": 8.91},
            {"invoice_id": 5, "customer_id": 20, "invoice_date": "2021-01-11", "billing_address": "541 Del Medio Ave", "billing_city": "Mountain View", "billing_state": "CA", "billing_country": "USA", "billing_postal_code": "94040-111", "total": 13.86},
            {"invoice_id": 6, "customer_id": 1, "invoice_date": "2021-01-19", "billing_address": "Av. Brigadeiro Faria Lima, 2170", "billing_city": "São José dos Campos", "billing_state": "SP", "billing_country": "Brazil", "billing_postal_code": "12227-000", "total": 0.99},
            {"invoice_id": 7, "customer_id": 3, "invoice_date": "2021-02-01", "billing_address": "1498 rue Bélanger", "billing_city": "Montréal", "billing_state": "QC", "billing_country": "Canada", "billing_postal_code": "H2G 1A7", "total": 1.98},
            {"invoice_id": 8, "customer_id": 5, "invoice_date": "2021-02-01", "billing_address": "Klanova 9/506", "billing_city": "Prague", "billing_state": None, "billing_country": "Czech Republic", "billing_postal_code": "14700", "total": 1.98},
            {"invoice_id": 9, "customer_id": 10, "invoice_date": "2021-02-02", "billing_address": "Rua Dr. Falcão Filho, 155", "billing_city": "São Paulo", "billing_state": "SP", "billing_country": "Brazil", "billing_postal_code": "01007-010", "total": 3.96},
            {"invoice_id": 10, "customer_id": 16, "invoice_date": "2021-02-03", "billing_address": "1600 Amphitheatre Parkway", "billing_city": "Mountain View", "billing_state": "CA", "billing_country": "USA", "billing_postal_code": "94043-1351", "total": 5.94},
            {"invoice_id": 11, "customer_id": 17, "invoice_date": "2021-02-18", "billing_address": "1 Microsoft Way", "billing_city": "Redmond", "billing_state": "WA", "billing_country": "USA", "billing_postal_code": "98052-8300", "total": 15.86},
            {"invoice_id": 12, "customer_id": 18, "invoice_date": "2021-03-05", "billing_address": "627 Broadway", "billing_city": "New York", "billing_state": "NY", "billing_country": "USA", "billing_postal_code": "10012-2612", "total": 9.90},
            {"invoice_id": 13, "customer_id": 19, "invoice_date": "2021-03-20", "billing_address": "1 Infinite Loop", "billing_city": "Cupertino", "billing_state": "CA", "billing_country": "USA", "billing_postal_code": "95014", "total": 11.88},
            {"invoice_id": 14, "customer_id": 6, "invoice_date": "2021-04-12", "billing_address": "Rilská 3174/6", "billing_city": "Prague", "billing_state": None, "billing_country": "Czech Republic", "billing_postal_code": "14300", "total": 7.92},
            {"invoice_id": 15, "customer_id": 7, "invoice_date": "2021-05-15", "billing_address": "Rotenturmstraße 4, 1010 Innere Stadt", "billing_city": "Vienne", "billing_state": None, "billing_country": "Austria", "billing_postal_code": "1010", "total": 4.95}
        ]
        conn.execute(invoices.insert(), invoice_data)

        # Invoice Lines
        line_data = [
            {"invoice_line_id": 1, "invoice_id": 1, "track_id": 1, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 2, "invoice_id": 1, "track_id": 2, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 3, "invoice_id": 2, "track_id": 3, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 4, "invoice_id": 2, "track_id": 4, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 5, "invoice_id": 2, "track_id": 5, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 6, "invoice_id": 2, "track_id": 6, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 7, "invoice_id": 3, "track_id": 7, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 8, "invoice_id": 3, "track_id": 8, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 9, "invoice_id": 3, "track_id": 9, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 10, "invoice_id": 3, "track_id": 10, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 11, "invoice_id": 3, "track_id": 11, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 12, "invoice_id": 3, "track_id": 12, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 13, "invoice_id": 4, "track_id": 13, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 14, "invoice_id": 4, "track_id": 14, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 15, "invoice_id": 4, "track_id": 15, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 16, "invoice_id": 4, "track_id": 16, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 17, "invoice_id": 4, "track_id": 17, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 18, "invoice_id": 4, "track_id": 18, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 19, "invoice_id": 4, "track_id": 19, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 20, "invoice_id": 4, "track_id": 20, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 21, "invoice_id": 4, "track_id": 21, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 22, "invoice_id": 5, "track_id": 25, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 23, "invoice_id": 5, "track_id": 26, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 24, "invoice_id": 5, "track_id": 27, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 25, "invoice_id": 5, "track_id": 28, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 26, "invoice_id": 6, "track_id": 32, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 27, "invoice_id": 10, "track_id": 33, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 28, "invoice_id": 11, "track_id": 34, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 29, "invoice_id": 11, "track_id": 35, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 30, "invoice_id": 12, "track_id": 36, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 31, "invoice_id": 13, "track_id": 37, "unit_price": 0.99, "quantity": 1},
            {"invoice_line_id": 32, "invoice_id": 13, "track_id": 38, "unit_price": 0.99, "quantity": 1}
        ]
        conn.execute(invoice_lines.insert(), line_data)

        # Playlists
        playlist_data = [
            {"playlist_id": 1, "name": "Music"},
            {"playlist_id": 2, "name": "Movies"},
            {"playlist_id": 3, "name": "TV Shows"},
            {"playlist_id": 4, "name": "Audiobooks"},
            {"playlist_id": 5, "name": "90’s Music"},
            {"playlist_id": 6, "name": "Heavy Metal Classics"},
            {"playlist_id": 7, "name": "Brazilian Beats"},
            {"playlist_id": 8, "name": "Classic Rock"}
        ]
        conn.execute(playlists.insert(), playlist_data)

        # Playlist Tracks
        pt_data = [
            {"playlist_id": 1, "track_id": 1},
            {"playlist_id": 1, "track_id": 2},
            {"playlist_id": 1, "track_id": 3},
            {"playlist_id": 1, "track_id": 4},
            {"playlist_id": 5, "track_id": 16},
            {"playlist_id": 5, "track_id": 17},
            {"playlist_id": 5, "track_id": 18},
            {"playlist_id": 6, "track_id": 2},
            {"playlist_id": 6, "track_id": 29},
            {"playlist_id": 6, "track_id": 30},
            {"playlist_id": 6, "track_id": 33},
            {"playlist_id": 8, "track_id": 25},
            {"playlist_id": 8, "track_id": 26},
            {"playlist_id": 8, "track_id": 27},
            {"playlist_id": 8, "track_id": 28}
        ]
        conn.execute(playlist_track.insert(), pt_data)

    def get_schema_summary(self) -> Dict[str, Any]:
        """Returns introspected schema summary with table names, columns, and foreign keys."""
        schema_dict = {}
        for table_name, table in metadata.tables.items():
            cols = []
            for col in table.columns:
                fk_str = ""
                if col.foreign_keys:
                    fk_targets = [f"{fk.column.table.name}.{fk.column.name}" for fk in col.foreign_keys]
                    fk_str = f" -> FK({', '.join(fk_targets)})"
                cols.append({
                    "name": col.name,
                    "type": str(col.type),
                    "primary_key": col.primary_key,
                    "foreign_key": fk_str
                })
            schema_dict[table_name] = cols
        return schema_dict

    def get_schema_prompt_text(self) -> str:
        """Formats the database schema into a compact text format for LLM prompting."""
        lines = ["Database Schema (PostgreSQL Dialect):"]
        for table_name, table in metadata.tables.items():
            col_defs = []
            for col in table.columns:
                pk = " [PK]" if col.primary_key else ""
                fk = ""
                if col.foreign_keys:
                    fk_target = list(col.foreign_keys)[0].target_fullname
                    fk = f" [FK -> {fk_target}]"
                col_defs.append(f"  {col.name} ({str(col.type).upper()}{pk}{fk})")
            lines.append(f"Table: {table_name}\n" + "\n".join(col_defs))
        return "\n\n".join(lines)

    def execute_in_sandbox(self, sql_query: str) -> Tuple[List[str], List[Dict[str, Any]], float]:
        """
        Executes a query against the read-only sandbox engine.
        Returns (columns, rows, execution_time_ms).
        """
        start_time = time.perf_counter()
        with self.ro_engine.connect() as conn:
            # For SQLite, we also explicitly enforce read-only pragma per connection
            if self.db_type == "sqlite":
                conn.execute(text("PRAGMA query_only = ON;"))
            
            result = conn.execute(text(sql_query))
            columns = list(result.keys()) if result.returns_rows else []
            rows = [dict(row._mapping) for row in result.fetchall()] if result.returns_rows else []
            
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return columns, rows, elapsed_ms


# Global DB Manager Singleton
db_manager = DatabaseManager()
