from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit, join_room
import random

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

ranks = ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]
suits = ["H","D","C","S"]

rooms = {}

def value(r):
    if r == "A": return 1
    if r in ["10","J","Q","K"]: return 0
    return int(r)

def create_deck():
    deck=[]
    for r in ranks:
        for s in suits:
            code_r = "0" if r=="10" else r
            deck.append({"rank":r,"suit":s,"code":code_r+s})
    random.shuffle(deck)
    return deck

@app.route("/")
def index():
    return render_template("index.html")

@socketio.on("join")
def join(data):
    room=data["room"]
    join_room(room)

    if room not in rooms:
        rooms[room]={"players":[], "deck":create_deck(),"hands":{}, "ready":{}}

    if request.sid not in rooms[room]["players"]:
        rooms[room]["players"].append(request.sid)

    if len(rooms[room]["players"])==2:
        socketio.emit("start", room=room)
    else:
        emit("waiting")

@socketio.on("play")
def play(data):
    room=data["room"]
    game=rooms[room]
    game["deck"]=create_deck()

    for p in game["players"]:
        game["hands"][p]=[game["deck"].pop(), game["deck"].pop()]
        game["ready"][p]=False
        emit("your_cards", game["hands"][p], room=p)

    emit("hide_cards", room=room)

@socketio.on("hit")
def hit(data):
    room=data["room"]
    game=rooms[room]
    p=request.sid

    if len(game["hands"][p])>=3: return

    card=game["deck"].pop()
    game["hands"][p].append(card)
    emit("your_cards", game["hands"][p], room=p)

@socketio.on("fight")
def fight(data):
    room=data["room"]
    game=rooms[room]
    p=request.sid
    game["ready"][p]=True

    if all(game["ready"].values()):
        players=game["players"]
        def calc(hand): return sum(value(c["rank"]) for c in hand)%10

        scores={p:calc(game["hands"][p]) for p in players}

        if scores[players[0]]>scores[players[1]]:
            winner="Player 1 Wins"
        elif scores[players[1]]>scores[players[0]]:
            winner="Player 2 Wins"
        else:
            winner="Tie"

        socketio.emit("reveal",{
            "hands":game["hands"],
            "winner":winner
        }, room=room)

if __name__=="__main__":
    socketio.run(app, host="0.0.0.0", port=5000)
