import torch
import torch.nn as nn

class SybilCNN(nn.Module):
    def __init__(self, input_dim=16, n_cls=3, dropout=0.30):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(1, 32, kernel_size=5, padding=2), nn.GELU(), nn.BatchNorm1d(32),
            nn.Conv1d(32, 64, kernel_size=5, padding=2), nn.GELU(), nn.BatchNorm1d(64),
            nn.Conv1d(64, 128, kernel_size=5, padding=2), nn.GELU(), nn.BatchNorm1d(128),
            nn.AdaptiveAvgPool1d(1),
        )
        self.fc = nn.Sequential(
            nn.Flatten(), nn.Linear(128, 128), nn.GELU(), nn.Dropout(dropout),
            nn.Linear(128, 64), nn.GELU(), nn.Dropout(dropout), nn.Linear(64, n_cls),
        )
    def forward(self, x):
        if x.ndim == 2:
            x = x.unsqueeze(1)
        return self.fc(self.conv(x))
