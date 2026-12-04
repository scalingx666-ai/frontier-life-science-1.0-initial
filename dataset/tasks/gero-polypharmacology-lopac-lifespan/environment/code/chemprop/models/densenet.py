import torch
from torch import nn


class LinearDenseLayer(nn.Module):
    def __init__(
        self,
        num_input_features: int,
        *,
        growth_rate: int,
        bottle_scale: int,
        activation: nn.Module,
        batchnorm: bool = False,
    ) -> None:

        super().__init__()
        self.input_size = num_input_features
        self.output_size = self.input_size + growth_rate
        bottle_output_size = int(growth_rate * bottle_scale)
        if bottle_output_size <= 0:
            raise ValueError(f"Bootle neck output should be positive integer "
                             f"{bottle_output_size} {growth_rate=} {bottle_scale=}")
        self.linear_bn = nn.Linear(in_features=self.input_size, out_features=bottle_output_size, bias=not batchnorm)
        self.linear_gr = nn.Linear(in_features=bottle_output_size, out_features=growth_rate, bias=not batchnorm)
        self.activation = activation

        if batchnorm:
            self.batchnorm_bn = nn.BatchNorm1d(num_features=bottle_output_size)
            self.batchnorm_gr = nn.BatchNorm1d(num_features=growth_rate)
        else:
            self.batchnorm_bn = nn.Identity()
            self.batchnorm_gr = nn.Identity()

        self.transformation = nn.Sequential(
            self.activation,
            self.linear_bn,
            self.batchnorm_bn,

            self.activation,
            self.linear_gr,
            self.batchnorm_gr,
        )

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"input_size={self.input_size}, "
            f"output_size={self.output_size}, "
            f"transformation={self.transformation})"
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        transformed_x = self.transformation(x)
        return torch.cat([x, transformed_x], dim=1)
