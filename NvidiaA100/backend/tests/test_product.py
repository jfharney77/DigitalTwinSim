"""Every named figure has a basis, and the figures agree with each other."""

from __future__ import annotations

from app import product
from app.product import BASIS


def test_every_named_figure_has_a_basis():
    names = [n for n, v in vars(product).items()
             if n.isupper() and isinstance(v, (int, float, str)) and not n.endswith("_URL")
             and n not in ("AMPERE", "PRODUCT", "PYTORCH", "ARITH")]
    assert set(names) == set(BASIS), sorted(set(names) ^ set(BASIS))


def test_tf32_layout_and_bits_dropped():
    assert 1 + product.TF32_EXPONENT_BITS + product.TF32_MANTISSA_BITS == 19
    assert product.TF32_EXPONENT_BITS == product.FP32_EXPONENT_BITS
    assert product.TF32_MANTISSA_BITS == product.FP16_MANTISSA_BITS
    assert (product.FP32_SIGNIFICAND, product.TF32_SIGNIFICAND, product.BITS_DROPPED) == (24, 11, 13)


def test_fp32_peak_is_the_cores_times_the_clock():
    """108 SMs x 64 cores x 2 operations per FMA x 1.41 GHz = 19.49 TFLOPS."""
    peak = product.SMS * product.FP32_CORES_PER_SM * 2 * product.BOOST_MHZ * 1e6 / 1e12
    assert abs(peak - product.FP32_TFLOPS) < 0.05


def test_tf32_is_eight_times_fp32_and_half_fp16():
    assert product.TF32_TFLOPS / product.FP32_TFLOPS == 8
    assert product.FP16_TFLOPS / product.TF32_TFLOPS == 2
    assert product.TF32_SPARSE_TFLOPS == 2 * product.TF32_TFLOPS
