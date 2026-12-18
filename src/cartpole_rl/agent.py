from copy import deepcopy

import numpy as np
import torch
from torch import nn


class Network(nn.Module):
    def __init__(self, dueling, hidden):
        super().__init__()
        self.body = nn.Sequential(nn.Linear(4, hidden[0]), nn.ReLU(),
                                  nn.Linear(hidden[0], hidden[1]), nn.ReLU())
        self.actions = nn.Linear(hidden[1], 2)
        self.value = nn.Linear(hidden[1], 1) if dueling else None

    def forward(self, state):
        features = self.body(state)
        a = self.actions(features)
        if self.value is None:
            return a
        # Centrar las ventajas hace que la media de Q sea V.
        return self.value(features) + a - a.mean(dim=-1, keepdim=True)


def bellman(reward, terminated, online, target, gamma, double):
    # Double elige con la red actual y evalúa con la red objetivo.
    selector = online if double else target
    action = selector.argmax(1, keepdim=True)
    future = target.gather(1, action).squeeze(1)
    return reward + gamma * (~terminated) * future


class ReplayBuffer:
    def __init__(self, capacity):
        self.capacity = capacity
        self.count = 0
        self.data = (np.empty((capacity, 4), np.float32), np.empty(capacity, np.int64),
                     np.empty(capacity, np.float32), np.empty((capacity, 4), np.float32),
                     np.empty(capacity, bool))

    def add(self, *transition):
        # Al llenarse, sobrescribe la transición más antigua.
        for column, item in zip(self.data, transition, strict=True):
            column[self.count % self.capacity] = item
        self.count += 1

    def sample(self, size):
        indices = np.random.choice(min(self.count, self.capacity), size, replace=False)
        return tuple(torch.from_numpy(column[indices]) for column in self.data)


class DQNAgent:
    def __init__(self, config):
        self.cfg = config
        self.net = Network(config["dueling"], config["hidden"])
        self.target = deepcopy(self.net) if config["target"] else self.net
        self.optimizer = torch.optim.Adam(self.net.parameters(), lr=config["learning_rate"])
        capacity = config["capacity"] if config["replay"] else config["batch"]
        self.buffer = ReplayBuffer(capacity)

    @torch.no_grad()
    def act(self, state):
        return self.net(torch.as_tensor(state)).argmax().item()

    def learn(self, step):
        c = self.cfg
        s, a, r, following, terminal = self.buffer.sample(c["batch"])
        with torch.no_grad():
            target = self.target(following)
            online = self.net(following) if c["double"] else target
            y = bellman(r, terminal, online, target, c["gamma"], c["double"])
        prediction = self.net(s).gather(1, a[:, None]).squeeze(1)
        loss = nn.functional.smooth_l1_loss(prediction, y)
        self.optimizer.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.net.parameters(), c["clip_norm"])
        self.optimizer.step()
        if c["target"] and step % c["target_update_freq"] == 0:
            self.target.load_state_dict(self.net.state_dict())
