from flask import Flask
from models import db

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///ujian.db"

db.init_app(app)

with app.app_context():
    db.create_all()


@app.route("/")
def beranda():
    return "Sistem ujian berjalan!"


if __name__ == "__main__":
    app.run(debug=True)