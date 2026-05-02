from flask import Flask, render_template, jsonify, request
import random
import math

app = Flask(__name__)

class PenaltyGame:
    def __init__(self):
        self.reset()
    
    def reset(self):
        self.player_score = 0
        self.goalie_score = 0
        self.current_round = 0
        self.game_over = False
        self.winner = None
        self.mode = None
        self.power = 0
        self.angle = 0
        self.goalie_x = 0
        self.goalie_y = 0
        self.ball_x = 0
        self.ball_y = 0
        self.ball_z = 0
        self.target_x = 0
        self.target_y = 0
        self.is_shooting = False
        self.is_saving = False
        self.result = None
        self.message = ""
    
    def set_mode(self, mode):
        self.mode = mode
        self.reset()
        return {"status": "success", "mode": mode}
    
    def start_round(self):
        self.current_round += 1
        self.is_shooting = False
        self.is_saving = False
        self.result = None
        self.message = ""
        self.ball_x = 0
        self.ball_y = 0
        self.ball_z = 0
        return {"status": "round_started", "round": self.current_round}
    
    def calculate_power(self, hold_time):
        max_power = 100
        min_power = 10
        max_hold_time = 3.0
        
        power = (hold_time / max_hold_time) * max_power
        power = max(min_power, min(max_power, power))
        
        deviation = random.uniform(-10, 10) * (1 - power / max_power)
        power += deviation
        
        self.power = max(min_power, min(max_power, power))
        return self.power
    
    def calculate_ball_trajectory(self, power, target_x, target_y):
        self.power = power
        self.target_x = target_x
        self.target_y = target_y
        
        angle_rad = math.atan2(target_y, target_x)
        self.angle = math.degrees(angle_rad)
        
        distance = 7.32
        time_to_goal = (distance * 10) / (power * 1.5)
        
        trajectory = []
        steps = 50
        for i in range(steps + 1):
            t = (i / steps) * time_to_goal
            progress = i / steps
            
            x = progress * 100
            y = target_x * progress
            z = target_y * progress + (progress * (1 - progress)) * (power / 20) * 10
            
            trajectory.append({
                "x": round(x, 2),
                "y": round(y, 2),
                "z": round(z, 2),
                "progress": progress
            })
        
        final_x = target_x
        final_z = target_y
        
        return {
            "trajectory": trajectory,
            "final_position": {"x": final_x, "z": final_z},
            "power": power,
            "time_to_goal": time_to_goal
        }
    
    def ai_goalie_save(self, ball_target_x, ball_target_z):
        reaction_time = random.uniform(0.2, 0.5)
        max_dive_distance = 80
        
        direction_x = random.uniform(-1, 1)
        direction_y = random.uniform(-0.5, 0.5)
        
        prediction_error = random.uniform(-25, 25)
        target_guess_x = ball_target_x + prediction_error
        
        dive_distance = min(max_dive_distance, abs(target_guess_x))
        dive_direction = 1 if target_guess_x > 0 else -1
        
        self.goalie_x = dive_direction * dive_distance
        self.goalie_y = direction_y * 40
        
        save_radius = 45
        goalie_width = 35
        goalie_height = 50
        
        dx = abs(self.goalie_x - ball_target_x)
        dy = abs(self.goalie_y - ball_target_z)
        
        is_saved = (dx < save_radius and dy < save_radius)
        
        return {
            "goalie_x": self.goalie_x,
            "goalie_y": self.goalie_y,
            "is_saved": is_saved,
            "distance_to_ball_x": round(dx, 2),
            "distance_to_ball_y": round(dy, 2),
            "save_radius": save_radius
        }
    
    def ai_striker_shoot(self):
        target_x = random.uniform(-60, 60)
        target_y = random.uniform(10, 70)
        power = random.uniform(40, 90)
        
        return {
            "target_x": target_x,
            "target_y": target_y,
            "power": power
        }
    
    def human_goalie_save(self, dive_x, dive_y):
        self.goalie_x = dive_x
        self.goalie_y = dive_y
        return {"goalie_x": dive_x, "goalie_y": dive_y}
    
    def check_goal(self, ball_x, ball_z, is_saved):
        goal_width_left = -70
        goal_width_right = 70
        goal_height_bottom = 0
        goal_height_top = 90
        
        is_on_target = (goal_width_left <= ball_x <= goal_width_right and
                       goal_height_bottom <= ball_z <= goal_height_top)
        
        if is_saved:
            return {"result": "saved", "message": "被门将扑出！"}
        elif not is_on_target:
            return {"result": "miss", "message": "偏出了！"}
        else:
            return {"result": "goal", "message": "球进了！"}
    
    def player_shoot(self, hold_time, target_x, target_y):
        power = self.calculate_power(hold_time)
        trajectory = self.calculate_ball_trajectory(power, target_x, target_y)
        goalie_result = self.ai_goalie_save(target_x, target_y)
        
        ball_final_x = trajectory["final_position"]["x"]
        ball_final_z = trajectory["final_position"]["z"]
        is_saved = goalie_result["is_saved"]
        
        goal_result = self.check_goal(ball_final_x, ball_final_z, is_saved)
        
        if goal_result["result"] == "goal":
            self.player_score += 1
        else:
            self.goalie_score += 1
        
        self.result = goal_result["result"]
        self.message = goal_result["message"]
        
        self.check_game_over()
        
        return {
            "trajectory": trajectory,
            "goalie": goalie_result,
            "result": self.result,
            "message": self.message,
            "player_score": self.player_score,
            "goalie_score": self.goalie_score,
            "game_over": self.game_over,
            "winner": self.winner
        }
    
    def goalie_save(self, dive_x, dive_y):
        ai_shot = self.ai_striker_shoot()
        power = ai_shot["power"]
        target_x = ai_shot["target_x"]
        target_y = ai_shot["target_y"]
        
        trajectory = self.calculate_ball_trajectory(power, target_x, target_y)
        
        self.human_goalie_save(dive_x, dive_y)
        
        save_radius = 45
        dx = abs(self.goalie_x - target_x)
        dy = abs(self.goalie_y - target_y)
        
        is_saved = (dx < save_radius and dy < save_radius)
        
        ball_final_x = trajectory["final_position"]["x"]
        ball_final_z = trajectory["final_position"]["z"]
        
        goal_result = self.check_goal(ball_final_x, ball_final_z, is_saved)
        
        if is_saved:
            self.player_score += 1
        else:
            self.goalie_score += 1
        
        self.result = "saved" if is_saved else goal_result["result"]
        self.message = "成功扑救！" if is_saved else goal_result["message"]
        
        self.check_game_over()
        
        return {
            "trajectory": trajectory,
            "goalie_x": self.goalie_x,
            "goalie_y": self.goalie_y,
            "ai_shot": ai_shot,
            "is_saved": is_saved,
            "distance_to_ball_x": round(dx, 2),
            "distance_to_ball_y": round(dy, 2),
            "save_radius": save_radius,
            "result": self.result,
            "message": self.message,
            "player_score": self.player_score,
            "goalie_score": self.goalie_score,
            "game_over": self.game_over,
            "winner": self.winner
        }
    
    def check_game_over(self):
        max_rounds = 5
        if self.current_round >= max_rounds:
            self.game_over = True
            if self.player_score > self.goalie_score:
                self.winner = "player"
            elif self.goalie_score > self.player_score:
                self.winner = "goalie"
            else:
                self.winner = "draw"
    
    def get_game_state(self):
        return {
            "mode": self.mode,
            "player_score": self.player_score,
            "goalie_score": self.goalie_score,
            "current_round": self.current_round,
            "game_over": self.game_over,
            "winner": self.winner,
            "result": self.result,
            "message": self.message,
            "power": self.power,
            "angle": self.angle,
            "ball_x": self.ball_x,
            "ball_y": self.ball_y,
            "ball_z": self.ball_z,
            "goalie_x": self.goalie_x,
            "goalie_y": self.goalie_y
        }

game = PenaltyGame()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/mode', methods=['POST'])
def set_mode():
    data = request.get_json()
    mode = data.get('mode')
    result = game.set_mode(mode)
    return jsonify(result)

@app.route('/api/round/start', methods=['POST'])
def start_round():
    result = game.start_round()
    return jsonify(result)

@app.route('/api/player/shoot', methods=['POST'])
def player_shoot():
    data = request.get_json()
    hold_time = data.get('hold_time', 1.0)
    target_x = data.get('target_x', 0)
    target_y = data.get('target_y', 50)
    
    result = game.player_shoot(hold_time, target_x, target_y)
    return jsonify(result)

@app.route('/api/goalie/save', methods=['POST'])
def goalie_save():
    data = request.get_json()
    dive_x = data.get('dive_x', 0)
    dive_y = data.get('dive_y', 0)
    
    result = game.goalie_save(dive_x, dive_y)
    return jsonify(result)

@app.route('/api/state', methods=['GET'])
def get_state():
    return jsonify(game.get_game_state())

@app.route('/api/reset', methods=['POST'])
def reset_game():
    mode = game.mode
    game.reset()
    if mode:
        game.set_mode(mode)
    return jsonify({"status": "reset", "mode": mode})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=1000, debug=True)
