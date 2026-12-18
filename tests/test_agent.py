import torch
from cartpole_rl.agent import bellman, Network, ReplayBuffer


def test_double():
    online = torch.tensor([[4., 1.]])
    target = torch.tensor([[2., 8.]])
    args = (torch.ones(1), torch.tensor([False]), online, target, 0.5)
    assert bellman(*args, False).item() == 5
    assert bellman(*args, True).item() == 2


def test_terminal_y_limite():
    q = torch.tensor([[4., 2.], [4., 2.]])
    # Caída frente a límite de tiempo con el palo aún en equilibrio.
    y = bellman(torch.ones(2), torch.tensor([True, False]), q, q, 0.5, False)
    assert y.tolist() == [1, 3]


def test_dueling():
    net = Network(True, [8, 8])
    x = torch.randn(5, 4)
    assert net(x).shape == (5, 2)
    torch.testing.assert_close(net(x).mean(1, keepdim=True), net.value(net.body(x)))


def test_buffer():
    b = ReplayBuffer(2)
    for i in range(3):
        b.add([i]*4, 0, 1, [i+1]*4, False)
    assert sorted(b.sample(2)[0][:, 0].tolist()) == [1, 2]
