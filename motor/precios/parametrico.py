"""Evalúa los conceptos paramétricos (~P) de un BC3 o de un .men de Adif.

La BPA no trae el precio de las unidades: trae un programa por familia (CIA010$) con
opciones, rendimientos y porcentajes. Aquí se ejecuta ese programa para un código
concreto (CIA010ab) y se obtiene su descompuesto y su precio.

Convenios del formato FIEBDC-3 que se aplican:
- cada parámetro es una letra (A, B, C, D, F, G...); la E se reserva para el error;
- la opción n-ésima es la letra n-ésima en minúscula, que además es su código;
- & es «y», @ es «o», <> es «distinto»; una comparación vale 1 o 0;
- las matrices se escriben por filas;
- %%X es un porcentaje sobre todo lo anterior (volumen escaso, costes indirectos).
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from itertools import product

LETRAS = "ABCDFGHIJKLMNOPQRSTUVWXYZ"          # sin la E
_TOK = re.compile(r'\s*(?:(\d+\.?\d*|\.\d+)|"([^"]*)"|([%$][A-Z][A-Z0-9_]*)|([A-Za-z]\w*)|(<>|<=|>=|[-+*/^&@=<>(),]))')
_CODIGO = re.compile(r"^\s*(%%[A-Z]+|[A-Z][A-Z0-9]{4,}[a-z]*)\s*:(.*)$", re.S)
_ASIGNA = re.compile(r"^\s*([%$][A-Z][A-Z0-9_]*)\s*(\([\d\s,]+\))?\s*=(.*)$", re.S)
ORDEN_PORCENTAJE = {"%%VOL": 0, "%%COMPPS": 1, "%%CIND": 9}


class ErrorPrograma(ValueError):
    """El programa de la familia no se puede interpretar."""


class CombinacionInexistente(ValueError):
    """La propia base dice que esa combinación de opciones no existe."""


def redondea(x, n: int = 2) -> float:
    return float(Decimal(repr(round(float(x), 9))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP))


def _sin_comentario(linea: str) -> str:
    dentro = False
    for i, c in enumerate(linea):
        if c == '"':
            dentro = not dentro
        elif c == "#" and not dentro:
            return linea[:i]
    return linea


@lru_cache(maxsize=200_000)
def _trocea(texto: str) -> tuple:
    t, p = [], 0
    texto = texto.rstrip()
    while p < len(texto):
        m = _TOK.match(texto, p)
        if not m:
            raise ErrorPrograma(f"símbolo no reconocido en «{texto[p:p + 30]}»")
        n, s, var, pal, op = m.groups()
        if n is not None:
            t.append(("n", float(n)))
        elif s is not None:
            t.append(("s", s))
        else:
            t.append(("v", var) if var else ("p", pal) if pal else ("o", op))
        p = m.end()
    return tuple(t)


class _Expr:
    """Analizador descendente: o < y < comparación < suma < producto < unario."""

    def __init__(self, texto, variables):
        self.v = variables
        self.t = _trocea(texto)
        self.i = 0

    def _op(self, *ops):
        if self.i < len(self.t) and self.t[self.i][0] == "o" and self.t[self.i][1] in ops:
            self.i += 1
            return self.t[self.i - 1][1]
        return None

    def _exige(self, op):
        if not self._op(op):
            raise ErrorPrograma(f"falta «{op}»")

    def lista(self):
        r = [self.o()]
        while self._op(","):
            if self.i >= len(self.t):         # coma final
                break
            r.append(self.o())
        if self.i != len(self.t):
            raise ErrorPrograma("sobra texto en la expresión")
        return r

    def o(self):
        a = self.y()
        while self._op("@"):
            b = self.y()
            a = float(bool(a) or bool(b))
        return a

    def y(self):
        a = self.comp()
        while self._op("&"):
            b = self.comp()
            a = float(bool(a) and bool(b))
        return a

    def comp(self):
        a = self.suma()
        while True:
            op = self._op("=", "<>", "<=", ">=", "<", ">")
            if not op:
                return a
            b = self.suma()
            a = float({"=": a == b, "<>": a != b, "<=": a <= b, ">=": a >= b, "<": a < b, ">": a > b}[op])

    def suma(self):
        a = self.prod()
        while True:
            op = self._op("+", "-")
            if not op:
                return a
            b = self.prod()
            if isinstance(a, str) or isinstance(b, str):
                a = _texto(a) + _texto(b)
            else:
                a = a + b if op == "+" else a - b

    def prod(self):
        a = self.un()
        while True:
            op = self._op("*", "/")
            if not op:
                return a
            b = self.un()
            if isinstance(a, str) or isinstance(b, str):   # "texto"*(condición)
                s, k = (a, b) if isinstance(a, str) else (b, a)
                a = s if k else ""
            elif op == "*":
                a = a * b
            else:
                if b == 0:
                    raise ErrorPrograma("división entre cero")
                a = a / b

    def un(self):
        if self._op("-"):
            return -self.un()
        if self._op("+"):
            return self.un()
        return self.pot()

    def pot(self):
        a = self.atomo()
        if self._op("^"):
            a = a ** self.un()
        return a

    def _args(self):
        r = [self.o()]
        while self._op(","):
            r.append(self.o())
        self._exige(")")
        return r

    def atomo(self):
        if self.i >= len(self.t):
            raise ErrorPrograma("expresión incompleta")
        k, x = self.t[self.i]
        self.i += 1
        if k in "ns":
            return x
        if k == "o" and x == "(":
            r = self.o()
            self._exige(")")
            return r
        if k == "v":
            idx = self._args() if self._op("(") else None
            if x not in self.v:
                raise ErrorPrograma(f"variable {x} sin definir")
            val = self.v[x]
            if idx is None:
                if isinstance(val, _Matriz):
                    raise ErrorPrograma(f"{x} es una matriz y falta el índice")
                return val
            if not isinstance(val, _Matriz):
                raise ErrorPrograma(f"{x} no es una matriz")
            return val.en(idx)
        if k == "p":
            if self._op("("):
                a = self._args()
                f = x.upper()
                if f == "ATOF":
                    m = re.match(r"\s*[-+]?\d*[.,]?\d+", _texto(a[0]))
                    return float(m.group(0).replace(",", ".")) if m else 0.0
                if f == "INT":
                    return float(int(a[0]))
                if f == "ABS":
                    return abs(a[0])
                if f == "ROUND":
                    return redondea(a[0], int(a[1]) if len(a) > 1 else 0)
                raise ErrorPrograma(f"función {x} no admitida")
            if len(x) == 1 and x.islower():
                return float(ord(x) - 96)
        raise ErrorPrograma(f"no se entiende «{x}»")


def _texto(x):
    if isinstance(x, str):
        return x
    return str(int(x)) if x == int(x) else str(x)


class _Matriz:
    def __init__(self, dims, vals):
        n = 1
        for d in dims:
            n *= d
        if len(vals) != n:
            raise ErrorPrograma(f"matriz de {n} valores con {len(vals)}")
        self.dims, self.vals = dims, vals

    def en(self, idx):
        if len(idx) != len(self.dims):
            raise ErrorPrograma("número de índices incorrecto")
        p = 0
        for i, d in zip(idx, self.dims):
            i = int(i)
            if not 1 <= i <= d:
                raise ErrorPrograma("índice fuera de la matriz")
            p = p * d + i - 1
        return self.vals[p]


class Familia:
    """Programa de una familia paramétrica."""

    def __init__(self, codigo: str, programa: str):
        self.codigo = codigo.rstrip("$")
        self.parametros: list[tuple[str, list[str]]] = []
        self.resumen = self.texto = ""
        self.sentencias: list[tuple[str, str, tuple, str]] = []
        self._lee(programa)

    def _lee(self, prog):
        prog = prog.replace("\r\n", "\n").replace("\r", "\n")
        for campo in ("TEXTO", "RESUMEN"):
            m = re.search(r"\\\s*" + campo + r"\s*\\(.*?)(?:\\|\Z)", prog, re.S | re.I)
            if m:
                setattr(self, campo.lower(), m.group(1).strip())
                prog = prog[:m.start()] + "\n" + prog[m.end():]
        for campo in ("PLIEGO", "CLAVES", "COMERCIAL"):
            prog = re.sub(r"\\\s*" + campo + r"\s*\\.*?(?:\\|\Z)", "\n", prog, flags=re.S | re.I)
        prog = "\n".join(_sin_comentario(l) for l in prog.split("\n"))

        # Parámetros: líneas que empiezan por «\\»; las opciones pueden seguir en la línea siguiente.
        resto, abierto = [], ""
        for l in prog.split("\n"):
            x = l.strip()
            if x.startswith("\\") and (not abierto or abierto.endswith("\\")):
                self._parametro(abierto)
                abierto = x
            elif abierto and (not abierto.endswith("\\") or
                              ("\\" in x and not _ASIGNA.match(x) and not _CODIGO.match(x))):
                abierto += " " + x if x else ""
            else:
                self._parametro(abierto)
                abierto = ""
                resto.append(l)
        self._parametro(abierto)
        prog = "\n".join(resto)
        actual = ""
        for l in prog.split("\n") + ["%Z9=0"]:
            nueva = _CODIGO.match(l) or _ASIGNA.match(l)
            if nueva and actual.count('"') % 2 == 0:
                self._sentencia(actual)
                actual = l
            else:
                actual += "\n" + l

    def _parametro(self, s):
        p = [x.strip() for x in s.strip("\\ ").split("\\")]
        if len(p) > 1:
            self.parametros.append((p[0], p[1:]))

    def _sentencia(self, s):
        s = s.strip()
        if not s:
            return
        m = _CODIGO.match(s)
        if m:
            self.sentencias.append(("r", m.group(1), (), m.group(2)))
            return
        m = _ASIGNA.match(s)
        if m:
            dims = tuple(int(x) for x in re.findall(r"\d+", m.group(2) or ""))
            self.sentencias.append(("a", m.group(1), dims, m.group(3)))
        elif s.strip("|\\ \t\n") and "\\" not in s:      # restos de textos o pliegos: no cuentan
            raise ErrorPrograma(f"sentencia no reconocida: «{s[:50]}»")

    def combinaciones(self) -> int:
        n = 1
        for _, o in self.parametros:
            n *= len(o)
        return n

    def codigos(self):
        for c in product(*(range(len(o)) for _, o in self.parametros)):
            yield self.codigo + "".join(chr(97 + i) for i in c)

    def opciones(self, codigo: str) -> dict[str, str]:
        suf = codigo[len(self.codigo):]
        return {n: o[ord(c) - 97] for (n, o), c in zip(self.parametros, suf)}

    def evalua(self, codigo: str, con_textos: bool = True):
        """Devuelve dict(recursos=[(código, rendimiento)], porcentajes, resumen, texto)."""
        suf = codigo[len(self.codigo):]
        if not codigo.startswith(self.codigo) or len(suf) != len(self.parametros):
            raise CombinacionInexistente(f"{codigo}: se esperaban {len(self.parametros)} letras")
        v = {}
        for letra, c, (nom, ops) in zip(LETRAS, suf, self.parametros):
            i = ord(c) - 96
            if not 1 <= i <= len(ops):
                raise CombinacionInexistente(f"{codigo}: «{nom}» no tiene la opción {c}")
            v["%" + letra], v["$" + letra] = float(i), ops[i - 1]
        rec: dict[str, float] = {}
        pct: dict[str, float] = {}
        for tipo, nom, dims, ex in self.sentencias:
            if tipo == "a":
                try:
                    vals = _Expr(ex, v).lista()
                    v[nom] = _Matriz(dims, vals) if dims else vals[0]
                except ErrorPrograma:
                    # Un texto mal escrito no cambia el precio; un número sí.
                    if nom[0] == "%":
                        raise
                    v.pop(nom, None)
                if nom == "%E" and not dims and v["%E"]:
                    raise CombinacionInexistente(f"{codigo}: combinación que la base marca como inexistente")
                continue
            r = _Expr(ex, v).lista()[0]
            d = pct if nom.startswith("%%") else rec
            d[nom] = d.get(nom, 0.0) + r
        out = dict(recursos=[(c, redondea(r, 4)) for c, r in rec.items() if redondea(r, 4)],
                   porcentajes=sorted(((c, r) for c, r in pct.items() if r),
                                      key=lambda x: ORDEN_PORCENTAJE.get(x[0], 5)))
        if con_textos:
            out["resumen"] = self._sustituye(self.resumen, v)
            out["texto"] = self._sustituye(self.texto, v)
        return out

    @staticmethod
    def _sustituye(t, v):
        def f(m):
            try:
                return _texto(_Expr(m.group(0), v).lista()[0])
            except ErrorPrograma:
                return m.group(0) if m.group(1) else ""
        return re.sub(r"[$%][A-Z](\([^()]*\))?(?![A-Za-z0-9_])", f, t).strip()
