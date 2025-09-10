import asyncio
import os
import random
import sqlite3
import tornado.web
import tornado.websocket


DB_PATH = os.path.join(os.path.dirname(__file__), "app.db")

class MainHandler(tornado.web.RequestHandler):
    def get(self):
        self.render("index.html")


class EchoWebSocket(tornado.websocket.WebSocketHandler):
    def __init__(self, application, request, **kwargs):
        super().__init__(application, request, **kwargs)
        self.db = application.settings['db']

    def open(self):
        print("WebSocket opened")
        cursor = self.db.execute(
                "SELECT text, sender, timestamp FROM messages ORDER BY timestamp ASC"
            )
        rows = cursor.fetchall()
        for row in rows:
            self.write_message({
                "type": "history",
                "text": row[0],
                "sender": row[1]
            })
        
        # Optional: Send a signal that history loading is complete
        self.write_message({"type": "history_complete"})

    def on_message(self, message):
        print(f'message: {message}')
        self.db.execute(
            "INSERT INTO messages (text, sender) VALUES (?, ?)",
            (message, "You")
        )
        response = self.prepare_response()
        self.db.execute(
            "INSERT INTO messages (text, sender) VALUES (?, ?)",
            (response, "Server")
        )
        self.db.commit()
        self.write_message({"type": "message", "text": response})
    
    def prepare_response(self):
        responses = ["Okeydokey", "you got it", ":thumbsup:"]
        return random.choice(responses)

    def on_close(self):
        print("WebSocket closed")


def make_app():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)

    # Create table if it doesn't exist
    conn.execute("""
      CREATE TABLE IF NOT EXISTS messages (
        text TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        sender TEXT NOT NULL
      )
    """)
    conn.commit()

    return tornado.web.Application([
        (r"/", MainHandler),
        (r"/ws", EchoWebSocket)
    ],
    static_path=os.path.join(os.path.dirname(__file__), "static"),
    template_path=os.path.join(os.path.dirname(__file__), "static"),
    db=conn,
    debug=True) # for hot reloading

async def main():
    app = make_app()
    app.listen(8888)
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
