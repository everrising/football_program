from flask import Flask, render_template, jsonify, request
import random
import math

app = Flask(__name__)

class Physics3D:
    GRAVITY = 9.8
    BALL_RADIUS = 0.11
    AIR_DENSITY = 1.225
    DRAG_COEFFICIENT = 0.47
    BALL_MASS = 0.45
    
    def __init__(self):
        self.reset()
    
    def reset(self):
        self.position = {'x': 0, 'y': 0, 'z': 0}
        self.velocity = {'x': 0, 'y': 0, 'z': 0}
        self.acceleration = {'x': 0, 'y': 0, 'z': 0}
        self.time = 0
        self.trajectory = []
    
    def set_initial_conditions(self, position, velocity):
        self.position = position.copy()
        self.velocity = velocity.copy()
        self.time = 0
        self.trajectory = []
    
    def calculate_drag_force(self):
        speed = math.sqrt(self.velocity['x']**2 + self.velocity['y']**2 + self.velocity['z']**2)
        if speed < 0.001:
            return {'x': 0, 'y': 0, 'z': 0}
        
        cross_sectional_area = math.pi * self.BALL_RADIUS**2
        drag_magnitude = 0.5 * self.AIR_DENSITY * speed**2 * self.DRAG_COEFFICIENT * cross_sectional_area
        
        drag_force = {
            'x': -drag_magnitude * self.velocity['x'] / speed,
            'y': -drag_magnitude * self.velocity['y'] / speed,
            'z': -drag_magnitude * self.velocity['z'] / speed
        }
        
        return drag_force
    
    def update(self, dt):
        drag_force = self.calculate_drag_force()
        
        self.acceleration = {
            'x': drag_force['x'] / self.BALL_MASS,
            'y': drag_force['y'] / self.BALL_MASS,
            'z': -self.GRAVITY + drag_force['z'] / self.BALL_MASS
        }
        
        self.velocity['x'] += self.acceleration['x'] * dt
        self.velocity['y'] += self.acceleration['y'] * dt
        self.velocity['z'] += self.acceleration['z'] * dt
        
        self.position['x'] += self.velocity['x'] * dt
        self.position['y'] += self.velocity['y'] * dt
        self.position['z'] += self.velocity['z'] * dt
        
        self.time += dt
        
        if self.position['z'] <= 0:
            self.position['z'] = 0
            return False
        
        return True
    
    def simulate_trajectory(self, initial_position, initial_velocity, max_time=5.0, dt=0.02):
        self.set_initial_conditions(initial_position, initial_velocity)
        self.trajectory = []
        
        while self.time < max_time and self.position['z'] >= 0:
            self.trajectory.append({
                'x': round(self.position['x'], 4),
                'y': round(self.position['y'], 4),
                'z': round(self.position['z'], 4),
                'vx': round(self.velocity['x'], 4),
                'vy': round(self.velocity['y'], 4),
                'vz': round(self.velocity['z'], 4),
                'time': round(self.time, 4),
                'progress': min(1.0, self.position['y'] / 11.0)
            })
            
            if not self.update(dt):
                break
        
        return self.trajectory

class GoalLineChecker:
    GOAL_WIDTH = 7.32
    GOAL_HEIGHT = 2.44
    BALL_RADIUS = 0.11
    GOAL_LINE_Y = 11.0
    
    @classmethod
    def is_ball_fully_over_goal_line(cls, ball_position):
        ball_front_y = ball_position['y'] + cls.BALL_RADIUS
        return ball_front_y > cls.GOAL_LINE_Y
    
    @classmethod
    def is_ball_in_goal_area(cls, ball_position):
        goal_left_x = -cls.GOAL_WIDTH / 2
        goal_right_x = cls.GOAL_WIDTH / 2
        goal_bottom_z = 0
        goal_top_z = cls.GOAL_HEIGHT
        
        ball_center_x = ball_position['x']
        ball_center_z = ball_position['z']
        
        ball_left_x = ball_center_x - cls.BALL_RADIUS
        ball_right_x = ball_center_x + cls.BALL_RADIUS
        ball_bottom_z = ball_center_z - cls.BALL_RADIUS
        ball_top_z = ball_center_z + cls.BALL_RADIUS
        
        ball_in_width = (ball_left_x > goal_left_x) and (ball_right_x < goal_right_x)
        ball_in_height = (ball_bottom_z > goal_bottom_z) and (ball_top_z < goal_top_z)
        
        return ball_in_width and ball_in_height
    
    @classmethod
    def check_goal(cls, ball_position):
        if not cls.is_ball_fully_over_goal_line(ball_position):
            return False, "球未完全越过门线"
        
        if not cls.is_ball_in_goal_area(ball_position):
            return False, "球未在球门范围内"
        
        return True, "球进了！"
    
    @classmethod
    def check_hit_post_or_crossbar(cls, ball_position):
        goal_left_x = -cls.GOAL_WIDTH / 2
        goal_right_x = cls.GOAL_WIDTH / 2
        goal_top_z = cls.GOAL_HEIGHT
        
        ball_left_x = ball_position['x'] - cls.BALL_RADIUS
        ball_right_x = ball_position['x'] + cls.BALL_RADIUS
        ball_bottom_z = ball_position['z'] - cls.BALL_RADIUS
        ball_top_z = ball_position['z'] + cls.BALL_RADIUS
        
        hit_left_post = (ball_left_x <= goal_left_x <= ball_right_x and
                        ball_bottom_z <= goal_top_z and
                        ball_top_z >= 0)
        hit_right_post = (ball_left_x <= goal_right_x <= ball_right_x and
                         ball_bottom_z <= goal_top_z and
                         ball_top_z >= 0)
        hit_crossbar = (ball_bottom_z <= goal_top_z <= ball_top_z and
                       ball_left_x >= goal_left_x - cls.BALL_RADIUS * 0.5 and
                       ball_right_x <= goal_right_x + cls.BALL_RADIUS * 0.5)
        
        if hit_left_post or hit_right_post:
            return True, "击中门柱"
        
        if hit_crossbar:
            return True, "击中横梁"
        
        return False, ""

class PenaltyGame:
    def __init__(self):
        self.physics = Physics3D()
        self.goal_checker = GoalLineChecker()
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
        self.ball_trajectory = []
    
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
    
    def calculate_ball_trajectory(self, power, target_x, target_z):
        self.power = power
        self.target_x = target_x
        self.target_y = target_z
        
        speed = 8 + (power / 100) * 18
        
        distance_to_goal = 11.0
        goal_height = 2.44
        
        initial_position = {'x': 0, 'y': 0, 'z': 0.11}
        
        target_x_m = (target_x / 100) * 3.66
        target_z_m = (target_z / 100) * 2.44
        
        time_estimate = distance_to_goal / speed
        
        angle_x_rad = math.atan2(target_x_m, distance_to_goal)
        angle_z_rad = math.atan2(target_z_m, distance_to_goal)
        
        vx = speed * math.sin(angle_x_rad)
        vy = speed * math.cos(angle_x_rad) * math.cos(angle_z_rad)
        
        vz_needed = (target_z_m + 0.5 * 9.8 * time_estimate**2) / time_estimate
        vz = vz_needed
        
        initial_velocity = {'x': vx, 'y': vy, 'z': vz}
        
        trajectory = self.physics.simulate_trajectory(initial_position, initial_velocity)
        
        self.ball_trajectory = trajectory
        
        final_position = trajectory[-1] if trajectory else initial_position
        
        mapped_trajectory = []
        for point in trajectory:
            mapped_x = (point['x'] / 3.66) * 100
            mapped_y = (point['y'] / 11.0) * 100
            mapped_z = (point['z'] / 2.44) * 100
            
            mapped_trajectory.append({
                "x": round(mapped_x, 2),
                "y": round(mapped_y, 2),
                "z": round(mapped_z, 2),
                "progress": round(point['progress'], 4),
                "time": round(point['time'], 4)
            })
        
        final_mapped_x = (final_position['x'] / 3.66) * 100
        final_mapped_z = (final_position['z'] / 2.44) * 100
        
        time_to_goal = 0
        for point in trajectory:
            if point['y'] >= 11.0:
                time_to_goal = point['time']
                break
        
        if time_to_goal == 0 and trajectory:
            time_to_goal = trajectory[-1]['time']
        
        return {
            "trajectory": mapped_trajectory,
            "final_position": {
                "x": round(final_mapped_x, 2),
                "z": round(final_mapped_z, 2),
                "real_x": round(final_position['x'], 4),
                "real_y": round(final_position['y'], 4),
                "real_z": round(final_position['z'], 4)
            },
            "power": power,
            "time_to_goal": round(time_to_goal, 4),
            "initial_velocity": {
                "x": round(vx, 4),
                "y": round(vy, 4),
                "z": round(vz, 4)
            }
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
    
    def check_goal(self, final_position, is_saved, trajectory):
        if is_saved:
            return {"result": "saved", "message": "被门将扑出！"}
        
        real_x = final_position.get('real_x', 0)
        real_y = final_position.get('real_y', 0)
        real_z = final_position.get('real_z', 0)
        
        ball_position = {'x': real_x, 'y': real_y, 'z': real_z}
        
        goal_line_crossed = False
        cross_position = None
        for point in trajectory:
            if point['y'] >= 11.0:
                point_3d = {
                    'x': (point['x'] / 100) * 3.66,
                    'y': (point['y'] / 100) * 11.0,
                    'z': (point['z'] / 100) * 2.44
                }
                if self.goal_checker.is_ball_fully_over_goal_line(point_3d):
                    goal_line_crossed = True
                    cross_position = point_3d
                    break
        
        if not goal_line_crossed:
            if real_z <= 0.05:
                return {"result": "miss", "message": "球落地了！"}
            else:
                return {"result": "miss", "message": "球未越过门线！"}
        
        check_position = cross_position if cross_position else ball_position
        
        is_goal, goal_message = self.goal_checker.check_goal(check_position)
        
        hit_post, post_message = self.goal_checker.check_hit_post_or_crossbar(check_position)
        
        if is_goal:
            if hit_post:
                return {"result": "goal", "message": "击中" + post_message + "后进球！"}
            else:
                return {"result": "goal", "message": goal_message}
        else:
            if hit_post:
                return {"result": "miss", "message": post_message + "！"}
            elif real_z > 2.44:
                return {"result": "miss", "message": "高出横梁！"}
            elif abs(real_x) > 3.66:
                return {"result": "miss", "message": "偏出球门！"}
            else:
                return {"result": "miss", "message": "未在球门范围内！"}
    
    def player_shoot(self, hold_time, target_x, target_y):
        power = self.calculate_power(hold_time)
        trajectory = self.calculate_ball_trajectory(power, target_x, target_y)
        goalie_result = self.ai_goalie_save(target_x, target_y)
        
        final_position = trajectory["final_position"]
        is_saved = goalie_result["is_saved"]
        
        goal_result = self.check_goal(final_position, is_saved, trajectory["trajectory"])
        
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
        
        final_position = trajectory["final_position"]
        
        goal_result = self.check_goal(final_position, is_saved, trajectory["trajectory"])
        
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
