"""NumPy ile yazılmış çok katmanlı sinir ağı (MLP) ve Adam eniyileyicisi.

    girdi x → [W1·x + b1] → ReLU → [W2·x + b2] → ReLU → … → [Wn·x + bn] → çıktı

İleri geçiş (`forward`) çıktıyı, geri yayılım (`gradients`) ise her ağırlığın hatayı ne kadar
etkilediğini zincir kuralıyla hesaplar. Türevlerin doğruluğu testte sayısal türevle denetlenir.
"""

import numpy as np

Parameters = list[np.ndarray]


class MLP:
    def __init__(
        self, sizes: tuple[int, ...], rng: np.random.Generator, dtype: type = np.float32
    ) -> None:
        """`sizes`: girdi, gizli katmanlar ve çıktının genişlikleri; ör. (49, 128, 128, 5)."""
        self.sizes = sizes
        self.parameters: Parameters = []  # W1, b1, W2, b2, …
        pairs = list(zip(sizes, sizes[1:], strict=False))
        for layer, (inputs, outputs) in enumerate(pairs):
            # He başlatması: ReLU'lu katmanlarda sinyal ne sönsün ne patlasın.
            weights = rng.normal(0.0, np.sqrt(2.0 / inputs), (inputs, outputs))
            if layer == len(pairs) - 1:
                weights *= 0.1  # Başta tüm eylemlerin tahmini 0'a yakın olsun.
            self.parameters += [weights.astype(dtype), np.zeros(outputs, dtype)]

    @property
    def layers(self) -> int:
        return len(self.parameters) // 2

    def predict(self, x: np.ndarray, parameters: Parameters | None = None) -> np.ndarray:
        """Yalnızca çıktı. `parameters`: başka bir ağırlık takımıyla (hedef ağ) hesaplamak için."""
        p = self.parameters if parameters is None else parameters
        for k in range(self.layers):
            x = x @ p[2 * k] + p[2 * k + 1]
            if k < self.layers - 1:
                x = np.maximum(x, 0.0)
        return x

    def forward(self, x: np.ndarray) -> list[np.ndarray]:
        """Her katmanın girdisi ve en sonda çıktı; geri yayılım için saklanır."""
        activations = [x]
        for k in range(self.layers):
            x = x @ self.parameters[2 * k] + self.parameters[2 * k + 1]
            if k < self.layers - 1:
                x = np.maximum(x, 0.0)
            activations.append(x)
        return activations

    def gradients(self, activations: list[np.ndarray], output_gradient: np.ndarray) -> Parameters:
        """Geri yayılım. `output_gradient`: hatanın ağın çıktısına göre türevi (yığın × çıktı)."""
        result: Parameters = [np.empty(0)] * len(self.parameters)
        gradient = output_gradient
        for k in reversed(range(self.layers)):
            result[2 * k] = activations[k].T @ gradient
            result[2 * k + 1] = gradient.sum(axis=0)
            if k > 0:
                # ReLU'nun türevi: çıktı pozitifse 1, değilse 0.
                gradient = (gradient @ self.parameters[2 * k].T) * (activations[k] > 0)
        return result

    def copy_parameters(self) -> Parameters:
        return [p.copy() for p in self.parameters]


class Adam:
    """Adam (Kingma & Ba, 2015): her ağırlığa, geçmiş türevlerine göre ayrı adım boyu."""

    def __init__(self, parameters: Parameters, beta1: float = 0.9, beta2: float = 0.999) -> None:
        self.beta1, self.beta2 = beta1, beta2
        self.mean = [np.zeros_like(p) for p in parameters]
        self.square = [np.zeros_like(p) for p in parameters]
        self.updates = 0

    def step(self, parameters: Parameters, gradients: Parameters, learning_rate: float) -> None:
        """Ağırlıkları yerinde (in-place) günceller."""
        self.updates += 1
        # Başta ortalamalar 0'dan başladığı için küçüktür; bu katsayı onu düzeltir.
        correction = np.sqrt(1 - self.beta2**self.updates) / (1 - self.beta1**self.updates)
        rate = float(learning_rate * correction)
        for p, g, mean, square in zip(parameters, gradients, self.mean, self.square, strict=True):
            mean *= self.beta1
            mean += (1 - self.beta1) * g
            square *= self.beta2
            square += (1 - self.beta2) * g * g
            p -= rate * mean / (np.sqrt(square) + 1e-8)
