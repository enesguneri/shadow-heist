# 4. Proposed Approach

## 4.1 Environment and Problem Formulation

The task is modeled as an episodic Markov decision process. The maps are stored as plain text files, and each character in the file stands for a wall, a floor cell, a shadow cell, the entrance, the treasure, the guard's starting cell or one of the guard's numbered patrol waypoints. When a map is loaded, it is checked: it has to be rectangular, its border has to be made of walls, it has to contain exactly one entrance and one treasure, and the treasure has to be reachable from the entrance. Two levels are used: an 8 × 8 map for quick tests and a 12 × 12 museum as the main map for the experiments.

Five actions can be chosen by the thief: up, down, left, right or wait. A move is carried out with probability 0.95. With probability 0.05, the thief slips to one of the two perpendicular directions instead, but waiting never slips. This rule is based on the stochastic grid world in the course textbook, and because of it a level cannot be solved just by memorizing a fixed sequence of moves. An episode is successful when the thief returns to the entrance with the treasure, and it fails when an alarm is raised or the guard steps into the thief's cell. If neither happens, the episode is stopped after 300 steps. This is treated as a truncation, so in the learning update the estimated value of the last state will still be used instead of being set to zero.

A cost of −1 is given for every step, and an extra −3 is given when the thief bumps into a wall. Picking up the treasure gives +50 and escaping with it gives +200. Each time the thief is noticed by the guard, a reward of −20 is given, and an alarm or capture gives −200. With the −20 penalty, the agent is warned before the episode is lost, so risky behavior is punished more often than it would be if only the final outcome was used.

## 4.2 The Reactive Guard

The guard is implemented as a finite state machine with two modes. In patrol mode, the shortest path between the waypoints is followed. However, at each step the guard may stop and look in a random direction (probability 0.10) or step to a random neighboring cell (probability 0.05). The starting direction and the first waypoint are chosen randomly in every episode.

A cell can be seen by the guard if it is within 4 cells (Euclidean distance), inside a 90° cone around the direction the guard is facing, and not hidden behind a wall. Walls are checked by drawing a straight line between the two cells with Bresenham's line algorithm. A visible thief is not always noticed. The probability of being noticed is 1.0 in an adjacent cell and decreases linearly to 0.4 at the edge of the range, and it is multiplied by 0.3 when the thief is in a shadow cell. Besides seeing, the guard can hear the thief. A noise is made by every move, even one that hits a wall, and a noise within a Manhattan distance of 2 is heard with probability 0.5. Waiting does not make any noise.

When the thief is noticed or heard, the guard switches to investigate mode, turns toward the source, walks there and looks around for three steps before going back to its patrol. The alarm is controlled by a **suspicion meter**. The meter is increased by one every time the thief is noticed, and the alarm is raised when it reaches two. If the thief is not noticed for ten steps, the meter is decreased by one. Hearing a noise makes the guard investigate, but the suspicion is not increased by it.

## 4.3 Learning Algorithms

The thief will be trained with tabular Q-learning. After every step, the value of the state-action pair that was just used is moved toward a target, which is made of the received reward and the discounted value of the best action in the next state:

EQ: Q(s, a) ← Q(s, a) + α [ r + γ · max_{a'} Q(s', a') − Q(s, a) ]   (1)

Here α is the learning rate and γ is the discount factor. SARSA will be implemented in the same way, but in its target the action a' that is actually taken in the next state is used:

EQ: Q(s, a) ← Q(s, a) + α [ r + γ · Q(s', a') − Q(s, a) ]   (2)

So in Q-learning the value of the best possible behavior is learned, and for this reason it is called off-policy. In SARSA, the value of the behavior that is actually followed is learned, including exploration, and it is called on-policy. At terminal states the future term is zero. The planned starting values are α = 0.1 and γ = 0.98. A high discount factor is needed because the largest reward is only received at the end of a long episode. With γ = 0.98, a reward of +200 that is 50 steps away still has a present value of about 73, but with γ = 0.9 this value would drop to about 1.

Actions are chosen with the **ε-greedy** strategy. With probability ε a random action is taken, and otherwise the action with the highest Q-value is taken. At the start ε is set to 1.0, and it is decreased during training until it reaches 0.05.

The Q-table is indexed by a discrete state, in which the thief's cell, whether the treasure is carried, the guard's position relative to the thief grouped into five ranges along each axis, the direction the guard is facing and whether the guard is investigating are stored. On the 12 × 12 map this gives at most about 57,600 states, with five actions for each of them. Two simple agents are used as baselines: a random agent, which has already been implemented, and an agent that follows the shortest path to the treasure and back and ignores the guard. With the second baseline, it will be shown how much of the learned agent's success comes from stealthy behavior and not only from path finding.

## 4.4 System Architecture and Workflow

The system is written in Python and is divided into modules for the environment, the agents, training, the web server and the web interface. The same reset/step interface as in the Gymnasium library is used by the environment, so the agents can interact with it only through observations, actions and rewards. All randomness comes from seeded random number generators, so a training run can be repeated exactly. During training, a summary of every episode will be recorded, and checkpoints of the Q-table will be saved from time to time together with the state of the random generators. In this way, any earlier episode can be replayed later. The general flowchart of training and evaluation is shown in Figure 1.

FIG: figures/fig1_workflow.png | Figure 1. General flowchart of training and evaluation in Shadow Heist.

## 4.5 Tools and Technologies

Python 3.12 is used in the project, with NumPy for the Q-table and for random number generation. pytest is used for unit testing, Ruff is used for linting and formatting, and the source code is managed with Git. A FastAPI server with WebSocket connections will be used to send the game state to the browser, where the museum will be drawn by Three.js as a 3D scene seen from above, together with the guard's field of view and the heat map of learned values. Matplotlib will be used to create the learning curves and the figures for the final report.

## 4.6 Evaluation Plan

After training, each agent will be evaluated for 1000 episodes with different random seeds, with exploration turned off. The main measures are the success rate, the detection rate (alarms and captures), the time-out rate, the average return and the average episode length. Learning curves will be used to show how these measures change during training. The planned experiments are a comparison of Q-learning and SARSA, a sensitivity analysis of α, γ and the ε decay, a comparison of two state encodings, and a scaling experiment. In the scaling experiment, the same design will be trained on 8 × 8, 12 × 12 and 16 × 16 versions of one map layout, to measure how much more experience is needed when the state space gets larger. Each experiment will be repeated with several seeds, and the results will be reported as mean and standard deviation.
