"""Generación de datos dummy para pruebas de clientes y transacciones."""

import random
from datetime import datetime, timedelta

import pandas as pd
from faker import Faker

# Configurar faker con locale en español genérico (no existe es_PY)
fake = Faker("es_ES")

# Parámetros
N = 1000  # cantidad de registros
clientes_ids = [fake.random_int(min=10000, max=99999) for _ in range(80)]  # 50 clientes

tipo_transacciones = [
    ("DEPOSITO", "Ingreso"),
    ("TRANSFERENCIA_ENTRANTE", "Ingreso"),
    ("TRANSFERENCIA_SALIENTE", "Egreso"),
    ("COMPRA_TARJETA", "Egreso"),
    ("RETIRO_CAJA", "Egreso"),
    ("PAGO_SERVICIOS", "Egreso"),
    ("INTERESES", "Ingreso"),
    ("COMISION", "Egreso"),
]

monedas = ["PYG", "USD"]

# Generar dataset
registros = []
for _ in range(N):
    cliente_id = random.choice(clientes_ids)
    tipo, categoria = random.choice(tipo_transacciones)
    monto = round(random.uniform(5000, 5000000), 2)
    moneda = random.choices(monedas, weights=[0.85, 0.15])[0]
    fecha = datetime.now() - timedelta(days=random.randint(0, 365))

    registros.append(
        {
            "transaction_id": fake.uuid4(),
            "cliente_id": cliente_id,
            "fecha": fecha.strftime("%Y-%m-%d %H:%M:%S"),
            "tipo_transaccion": tipo,
            "categoria": categoria,
            "monto": monto,
            "moneda": moneda,
            "descripcion": fake.sentence(nb_words=5),
            "canal": random.choice(["APP", "WEB", "CAJERO", "VENTANILLA"]),
            "estado": random.choice(["CONFIRMADO", "PENDIENTE", "REVERSADO"]),
            "referencia": fake.bban(),
        }
    )

# Convertir a DataFrame
transacciones_df = pd.DataFrame(registros)

# Guardar como CSV
transacciones_df.to_csv("transacciones_dummy.csv", index=False, encoding="utf-8")
transacciones_df.columns
print(transacciones_df.head(10))
