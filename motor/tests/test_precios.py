"""Pruebas del cálculo de unidades paramétricas con una familia SINTÉTICA (inventada)."""
import pytest

from motor.precios.parametrico import CombinacionInexistente, ErrorPrograma, Familia, redondea
from motor.precios.precio import precio

PROGRAMA = r'''\TUBO \ M32 \ M50 \
\TRABAJO\Diurno\Nocturno\
\TERRENO\blando\medio\
duro\
#Declaraciones
$E="Combinación inexistente"
%E=(%A=b & %C=c)
%R(2,3)= 0.1, 0.2, 0.3,   # M32
         0.4, 0.5, 0.6    # M50
$L(2)="D","N"
MOX0000100: %R(%A,%C)*(%B=a)
MOX0000101: %R(%A,%C)*(%B=b)
MNX0000001: 1*(%A=a)      # tubo "M32"
MNX0000002: 1*(%A=b)
MNX0000003: 2*(%C=a @ %C=b)
MNX0000003: 1
%%VOL: 0.20*(%B=b)
%%CIND: 0.06
\RESUMEN\Tubo $A en terreno $C. ($L(%B)/-)\
\TEXTO\Tubo $A.
Trabajo: $B\
'''
RECURSOS = {"MOX0000100": 20.0, "MOX0000101": 25.0, "MNX0000001": 3.0, "MNX0000002": 5.0, "MNX0000003": 0.333}


def test_parametros_y_codigos():
    f = Familia("XXX010$", PROGRAMA)
    assert [n for n, _ in f.parametros] == ["TUBO", "TRABAJO", "TERRENO"]
    assert f.parametros[2][1] == ["blando", "medio", "duro"]      # sigue en la línea de abajo
    assert f.combinaciones() == 12 == len(list(f.codigos()))


def test_matriz_por_filas_y_textos():
    r = Familia("XXX010$", PROGRAMA).evalua("XXX010bab")
    assert dict(r["recursos"]) == {"MOX0000100": 0.5, "MNX0000002": 1.0, "MNX0000003": 3.0}
    assert r["resumen"] == "Tubo M50 en terreno medio. (D/-)"


def test_precio_con_porcentajes_en_orden():
    p, lineas = precio(Familia("XXX010$", PROGRAMA), RECURSOS, "XXX010aba")
    # 0,1 x 25 + 3 + 3 x 0,333 = 6,50; +20 % = 7,80; +6 % = 8,27
    assert p == 8.27
    assert [l[0] for l in lineas[-2:]] == ["%%VOL", "%%CIND"]


def test_no_inventa():
    f = Familia("XXX010$", PROGRAMA)
    with pytest.raises(CombinacionInexistente):
        f.evalua("XXX010bac")           # la base la marca como inexistente
    with pytest.raises(CombinacionInexistente):
        f.evalua("XXX010aad")           # opción que no hay
    with pytest.raises(CombinacionInexistente):
        f.evalua("XXX010aa")            # falta una letra
    with pytest.raises(ErrorPrograma):
        precio(f, {}, "XXX010aaa")      # recurso sin precio


def test_redondeo_comercial():
    assert redondea(1.005) == 1.01 and redondea(2.675) == 2.68
