"""Noise conditions for the authors' Pong engine (github.com/aswinpaul/adaptive-behaviour).

eye_noise  : with this probability the player sees a random game state instead of the real one
hand_noise : with this probability the game executes a random action instead of the chosen one
relative   : the player sees only ball-x and (ball row - paddle row), like the cultures (Kagan 2022)
hide_paddle: the player sees the ball but not its own paddle (paddle row always reported as 0)

Each seed runs in its own fresh Python process, like the authors' run_baseline.py.
Results are appended to a CSV after every seed, so a stopped run can simply be restarted.
"""
import os, sys, csv, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")   # same as the authors' run_baseline.py
import numpy as np

REPO = os.environ.get("ADAPTIVE_REPO", "/content/adaptive-behaviour")


def _setup_engine():
    R = os.path.join(REPO, "adaptive_behaviour")
    for p in (R, R + "/pong/env", R + "/pong/runners"):
        if p not in sys.path:
            sys.path.insert(0, p)
    work = f"/tmp/pong_run_{os.getpid()}"
    os.makedirs(work, exist_ok=True)
    os.chdir(work)
    if not os.path.lexists("test.out"):
        os.symlink("/dev/null", "test.out")
    import revision_runners as rr
    return rr


def make_noisy_player(rr, player, seed, eye_noise=0.0, hand_noise=0.0, relative=False, hide_paddle=False):
    class NoisyPlayer(rr.Policy):
        def __init__(self):
            self.player = player
            self.rng = np.random.default_rng(1000 + seed)
            self.seen = None
            self.chosen = None
            self.n_looks = self.n_eye = self.n_acts = self.n_hand = 0

        def look(self, obs):
            ball_x, ball_y, paddle_y = int(obs[0]), int(obs[1]), int(obs[2])
            self.n_looks += 1
            if eye_noise and self.rng.random() < eye_noise:
                self.n_eye += 1
                ball_x = int(self.rng.integers(0, 38))
                ball_y = int(self.rng.integers(0, 8))
                paddle_y = int(self.rng.integers(0, 8))
            if relative:
                gap = ball_y - paddle_y + 7               # 0..14
                return [ball_x, gap // 8, gap % 8]        # packed into the same 2432-row table
            if hide_paddle:
                return [ball_x, ball_y, 0]                # paddle position withheld
            return [ball_x, ball_y, paddle_y]

        def start_episode(self):
            self.seen = None
            self.player.start_episode()

        def act(self, obs):
            if self.seen is None:
                self.seen = self.look(obs)
            self.chosen = self.player.act(self.seen)
            self.n_acts += 1
            if hand_noise and self.rng.random() < hand_noise:
                self.n_hand += 1
                return int(self.rng.integers(0, 3))
            return self.chosen

        def learn(self, obs, action, next_obs, hit, done):
            next_seen = self.look(next_obs)
            # the player learns from what it saw and what it meant to do
            self.player.learn(self.seen, self.chosen, next_seen, hit, done)
            self.seen = None if done else next_seen

    return NoisyPlayer()


def one_seed(args):
    player_name, cond_name, cond, seed, wrap = args
    rr = _setup_engine()
    base = rr.BASELINES[player_name](seed)
    p = make_noisy_player(rr, base, seed, **cond) if wrap else base
    t = time.time()
    d = rr.run_seed(p, seed=seed)
    w = d.groupby("half").hit_count.mean()
    row = dict(player=player_name, condition=cond_name, seed=seed,
               early=float(w.get(0.0, np.nan)), later=float(w.get(1.0, np.nan)),
               eye_rate=(p.n_eye / p.n_looks) if wrap and p.n_looks else 0.0,
               hand_rate=(p.n_hand / p.n_acts) if wrap and p.n_acts else 0.0,
               seconds=round(time.time() - t, 1))
    return row


CONDITIONS = {
    "clean":    {},
    "eye05":    {"eye_noise": 0.05}, "eye10": {"eye_noise": 0.10}, "eye15": {"eye_noise": 0.15},
    "eye25":    {"eye_noise": 0.25}, "eye40": {"eye_noise": 0.40},
    "hand05":   {"hand_noise": 0.05}, "hand10": {"hand_noise": 0.10},
    "hand20":   {"hand_noise": 0.20}, "hand30": {"hand_noise": 0.30},
    "relative": {"relative": True},
}
PLAN = {
    "DynaQ":        list(CONDITIONS),
    "DynaQ-replay": list(CONDITIONS),
    "Heuristic":    [c for c in CONDITIONS if c != "relative"],
}
FIELDS = ["player", "condition", "seed", "early", "later", "eye_rate", "hand_rate", "seconds"]


def run_plan(player_name, out_csv, seeds=100, conditions=None, workers=2):
    """Run every condition for one player. Skips seeds already in out_csv (resume)."""
    import multiprocessing as mp
    done = set()
    if os.path.exists(out_csv):
        with open(out_csv) as f:
            for r in csv.DictReader(f):
                done.add((r["player"], r["condition"], int(r["seed"])))
    else:
        with open(out_csv, "w", newline="") as f:
            csv.DictWriter(f, FIELDS).writeheader()
    jobs = [(player_name, c, CONDITIONS[c], s, True)
            for c in (conditions or PLAN[player_name]) for s in range(seeds)
            if (player_name, c, s) not in done]
    print(f"{player_name}: {len(jobs)} runs to do ({len(done)} already saved)", flush=True)
    ctx = mp.get_context("spawn")
    with ctx.Pool(workers, maxtasksperchild=1) as pool:
        for i, row in enumerate(pool.imap_unordered(one_seed, jobs), 1):
            with open(out_csv, "a", newline="") as f:
                csv.DictWriter(f, FIELDS).writerow(row)
            if i % 10 == 0 or i == len(jobs):
                print(f"  {i}/{len(jobs)} done  (last: {row['condition']} seed {row['seed']} -> {row['later']:.2f})", flush=True)
