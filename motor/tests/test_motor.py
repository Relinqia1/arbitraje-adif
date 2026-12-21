"""Pruebas del esqueleto con un proyecto SINTÉTICO (inventado, sin datos de cliente)."""
from pathlib import Path

import pytest

from motor.agentes import Contexto, por_defecto
from motor.lector import leer_proyecto, patrones
from motor.lector.bc3 import leer_bc3
from motor.orquestador import Orquestador
from motor.registro import CAMPOS, Hallazgo, Registro

FX = Path(__file__).parent / "fixtures"
BC3 = FX / "proyecto_prueba.bc3"
MEM = FX / "memoria_prueba.txt"


def test_catorce_campos():
    assert len(CAMPOS) == 14
    assert len(Hallazgo(id="X").campos_vacios()) == 14


def test_patrones_pk_y_linea():
    assert patrones.pks("PK 412+350, P.K. 33,120 e importe 1.234,56") == [412350.0, 33120.0]
    assert patrones.rangos_pk("entre los PK 128+750 y 120+300") == [(120300.0, 128750.0)]
    assert patrones.lineas("Línea 300 y L-600") == ["300", "600"]


def test_bc3_partidas_y_mediciones():
    doc, titulo, partidas, avisos = leer_bc3(BC3)
    assert not avisos
    assert set(partidas) == {"USE0010010", "UAG0020020", "UAR003W030"}
    s = partidas["USE0010010"]
    assert s.medicion == 3 and s.capitulo[-1].startswith("01.01")
    assert [m.pk for m in s.lineas_medicion if m.pk] == [120450.0, 124100.0]
    assert s.precio > 4200                        # calculado desde el descompuesto
    assert partidas["UAR003W030"].no_bpa          # 7º carácter W


def test_ficha_alcance_inventario_y_cadena():
    f = leer_proyecto([BC3, MEM], codigo="PRUEBA")
    assert f.alcance.lineas[0] == "336"
    assert (f.alcance.pk_min, f.alcance.pk_max) == (120300.0, 128750.0)
    assert ("Villafranca", "Benicarló") in [(t.origen, t.destino) for t in f.alcance.tramos]
    tipos = {e.tipo: e for e in f.elementos}
    assert {"senal", "motor_aguja", "armario", "contador_ejes"} <= set(tipos)
    assert tipos["contador_ejes"].partidas == []      # lo dice la memoria, no lo paga nadie
    # atornillar el armario: tornillo pagado, arandela y tuerca no
    arm = tipos["armario"].id
    acts = [a.id for a in f.actividades if a.verbo == "atornillar" and a.elemento_id == arm]
    est = {v.recurso_esperado: v.estado for v in f.vinculos if v.actividad_id in acts}
    assert est == {"tornillo": "pagado", "arandela": "no_encontrado", "tuerca": "no_encontrado"}
    # la norma: requisitos del verbo, sin norma atada todavía -> veredicto «calla»
    req = {r.id: r for r in f.requisitos}
    assert req["ATO-CALC"].tipo == "calculo" and req["ATO-CALC"].veredicto == "calla"
    assert "ET 03.365.405.4" in [n.codigo for n in f.normas]


def test_texto_incluye_y_descompuesto_no_paga():
    """Caso tipo timonerías del 0317: el texto dice «con 2 timonerías», el descompuesto no las paga."""
    f = leer_proyecto([BC3], codigo="PRUEBA")
    inc = {a.objeto: a.id for a in f.actividades if a.verbo == "incluye" and a.fuente.partida == "UAG0020020"}
    est = {v.recurso_esperado: v.estado for v in f.vinculos if v.actividad_id in inc.values()}
    assert est == {"timoneria": "no_encontrado", "bastidor": "pagado"}


def test_orquestador_registro(tmp_path):
    db = tmp_path / "r.sqlite"
    ctx = Contexto(registro=Registro(str(db)), entradas=[str(BC3), str(MEM)], codigo="PRUEBA")
    Orquestador(por_defecto()).ejecutar(ctx)
    hs = ctx.registro.todos()
    assert len({h.id for h in hs}) == len(hs)
    titulos = " | ".join(h.titulo for h in hs)
    assert "arandela" in titulos and "contador_ejes" in titulos
    assert any(h.id.startswith("T") and "timoneria" in h.titulo for h in hs)
    calc = next(h for h in hs if h.titulo.startswith("ATO-CALC"))
    assert calc.bloque == 2 and calc.veredicto == "calla" and calc.pregunta
    # persiste y se relee
    r2 = Registro(str(db))
    assert len(r2.todos()) == len(hs)
    n = r2.db.execute("SELECT count(*) FROM partida WHERE proyecto='PRUEBA'").fetchone()[0]
    assert n == 3


def test_pdf(tmp_path):
    rl = pytest.importorskip("reportlab.pdfgen.canvas")
    pdf = tmp_path / "Memoria.pdf"
    c = rl.Canvas(str(pdf))
    y = 800
    import textwrap
    for parrafo in MEM.read_text(encoding="utf-8").splitlines():
        for linea in textwrap.wrap(parrafo, 90) or [""]:
            c.drawString(40, y, linea)
            y -= 14
    c.save()
    f = leer_proyecto([BC3, pdf], codigo="PRUEBA")
    assert f.documentos[1].tipo == "memoria"
    assert (f.alcance.pk_min, f.alcance.pk_max) == (120300.0, 128750.0)
    assert any(e.tipo == "contador_ejes" for e in f.elementos)
