from flask import Flask, render_template, request, jsonify
import random

app = Flask(__name__)

SUITS = ['♠', '♥', '♦', '♣']
RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
RANK_VALUES = {rank: i for i, rank in enumerate(RANKS)}

class Card:
    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank
    def __repr__(self):
        return f"{self.rank}{self.suit}"
    def value(self):
        return RANK_VALUES[self.rank]

class Player:
    def __init__(self, name, is_human=False):
        self.name = name
        self.hand = []
        self.tricks_won = 0
        self.is_human = is_human
    def play_card(self, lead_suit=None):
        if self.is_human:
            return None  # Human plays via UI
        valid_cards = [card for card in self.hand if card.suit == lead_suit]
        if not valid_cards:
            card = random.choice(self.hand)
        else:
            card = random.choice(valid_cards)
        self.hand.remove(card)
        return card

class Game:
    def __init__(self):
        self.players = [Player(f"Player {i+1}", is_human=(i==0)) for i in range(4)]
        self.deck = [Card(suit, rank) for suit in SUITS for rank in RANKS]
        random.shuffle(self.deck)
        for i in range(10):
            for player in self.players:
                player.hand.append(self.deck.pop())
        self.current_trick = []
        self.lead_suit = None
        self.turn = 0
        self.trick_number = 0
    def play_card(self, player_index, card_str=None):
        player = self.players[player_index]
        if player.is_human:
            suit, rank = card_str[-1], card_str[:-1]
            card = next(c for c in player.hand if c.suit == suit and c.rank == rank)
            player.hand.remove(card)
        else:
            card = player.play_card(self.lead_suit)
        if not self.current_trick:
            self.lead_suit = card.suit
        self.current_trick.append((player_index, card))
        self.turn += 1
        if self.turn == 4:
            winner = self.resolve_trick()
            self.players[winner].tricks_won += 1
            self.trick_number += 1
            self.turn = 0
            self.current_trick = []
            self.lead_suit = None
        return card
    def resolve_trick(self):
        lead_suit = self.lead_suit
        valid_cards = [(i, c) for i, c in self.current_trick if c.suit == lead_suit]
        winner = max(valid_cards, key=lambda x: x[1].value())[0]
        return winner
    def is_game_over(self):
        return self.trick_number == 10
    def get_winner(self):
        max_tricks = max(p.tricks_won for p in self.players)
        winners = [p.name for p in self.players if p.tricks_won == max_tricks]
        return winners

game = Game()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/state')
def state():
    return jsonify({
        'hand': [str(card) for card in game.players[0].hand],
        'trick': [f"{game.players[i].name}: {str(card)}" for i, card in game.current_trick],
        'trick_number': game.trick_number,
        'tricks_won': {p.name: p.tricks_won for p in game.players},
        'game_over': game.is_game_over(),
        'winner': game.get_winner() if game.is_game_over() else None
    })

@app.route('/play', methods=['POST'])
def play():
    data = request.json
    card_str = data['card']
    game.play_card(0, card_str)
    for i in range(1, 4):
        if game.turn < 4:
            game.play_card(i)
    return jsonify(success=True)

@app.route('/reset')
def reset():
    global game
    game = Game()
    return jsonify(success=True)

if __name__ == '__main__':
    app.run(debug=True)
