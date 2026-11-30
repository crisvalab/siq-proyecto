from pathlib import Path

import pytest
from pydantic import ValidationError

from siq_proyecto.modelo import (
    Abastecimiento,
    Actividad,
    Candidato,
    Destino,
    Origen,
    Proyecto,
    cargar,
    guardar,
)


EJEMPLO = Path(__file__).parent.parent / "proyectos" / "ejemplo.yaml"


def test_cargar_abastecimiento_completo():
    proyecto = cargar(EJEMPLO)

    abastecimiento = proyecto.abastecimiento
    assert abastecimiento is not None
    assert [origen.id for origen in abastecimiento.origenes] == ["P1", "P2", "P3"]
    assert [destino.demanda for destino in abastecimiento.destinos] == [
        20,
        30,
        10,
        15,
        10,
    ]
    assert [candidato.id for candidato in abastecimiento.candidatos[:2]] == [
        "1-S",
        "1-L",
    ]
    assert abastecimiento.coste_transporte["P1"]["C1"] == 2


def test_actividad_aplica_valores_predeterminados():
    actividad = Actividad(id="T1", duracion=4)

    assert actividad.nombre is None
    assert actividad.precedentes == []
    assert actividad.reduccion_max == 0
    assert actividad.coste == 0
    assert actividad.recurso == 0
    assert actividad.duracion_opt is None
    assert actividad.duracion_pes is None


@pytest.mark.parametrize(
    ("datos"),
    [
        {"id": "T1", "duracion": -1},
        {"id": "T1", "duracion": 5, "reduccion_max": -1},
    ],
)
def test_actividad_rechaza_valores_negativos(datos):
    with pytest.raises(ValidationError):
        Actividad(**datos)


def test_guardar_omite_valores_none(tmp_path):
    proyecto = Proyecto(
        nombre="Proyecto mínimo",
        actividades=[Actividad(id="T1", nombre=None, duracion=3)],
    )
    ruta = tmp_path / "proyecto_minimo.yaml"

    guardar(proyecto, ruta)
    contenido = ruta.read_text(encoding="utf-8")

    assert "nombre:" not in contenido.split("actividades:", 1)[1]
    assert cargar(ruta) == proyecto


def test_construir_todas_las_entidades_del_modelo():
    proyecto = Proyecto(
        nombre="Prueba",
        unidad_tiempo="horas",
        moneda="EUR",
        actividades=[
            Actividad(
                id="A",
                nombre="Preparar",
                duracion=2,
                duracion_opt=1,
                duracion_pes=3,
            )
        ],
        abastecimiento=Abastecimiento(
            origenes=[Origen(id="O1", capacidad=100, coste_fijo=10)],
            destinos=[Destino(id="D1", demanda=80)],
            candidatos=[
                Candidato(
                    id="C1",
                    localizacion="L1",
                    coste=50,
                    capacidad=90,
                    mantenimiento=5,
                )
            ],
            coste_transporte={"O1": {"D1": 2.5}},
        ),
    )

    assert proyecto.actividades[0].duracion_opt == 1
    assert proyecto.abastecimiento is not None
    assert proyecto.abastecimiento.origenes[0].coste_fijo == 10
    assert proyecto.abastecimiento.destinos[0].demanda == 80
    assert proyecto.abastecimiento.candidatos[0].capacidad == 90
    assert proyecto.abastecimiento.coste_transporte["O1"]["D1"] == 2.5
