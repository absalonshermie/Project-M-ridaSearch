"""Generador de datos SINTÉTICOS con el mismo formato que CPdescarga.txt (para desarrollo,
pruebas y ensayar la ronda sorpresa). NO sustituye al archivo oficial para el benchmark final."""
import random

HEADER_NOTE = ("El Catálogo Nacional de Códigos Postales, es elaborado por Correos de México "
               "y se proporciona en forma gratuita para uso particular. (DATOS SINTÉTICOS)")
HEADER = ("d_codigo|d_asenta|d_tipo_asenta|D_mnpio|d_estado|d_ciudad|d_CP|c_estado|c_CP|"
          "c_oficina|c_tipo_asenta|c_mnpio|id_asenta_cpcons|d_zona|c_cve_ciudad")

STATES = [("Aguascalientes", 20, 20), ("Baja California", 21, 22), ("Baja California Sur", 23, 23),
          ("Campeche", 24, 24), ("Coahuila de Zaragoza", 25, 27), ("Colima", 28, 28),
          ("Chiapas", 29, 30), ("Chihuahua", 31, 33), ("Ciudad de México", 1, 16),
          ("Durango", 34, 35), ("Guanajuato", 36, 38), ("Guerrero", 39, 41), ("Hidalgo", 42, 43),
          ("Jalisco", 44, 49), ("México", 50, 57), ("Michoacán de Ocampo", 58, 61),
          ("Morelos", 62, 62), ("Nayarit", 63, 63), ("Nuevo León", 64, 67), ("Oaxaca", 68, 71),
          ("Puebla", 72, 75), ("Querétaro", 76, 76), ("Quintana Roo", 77, 77),
          ("San Luis Potosí", 78, 79), ("Sinaloa", 80, 82), ("Sonora", 83, 85), ("Tabasco", 86, 86),
          ("Tamaulipas", 87, 89), ("Tlaxcala", 90, 90), ("Veracruz de Ignacio de la Llave", 91, 96),
          ("Yucatán", 97, 97), ("Zacatecas", 98, 99)]
MUNI = ["Benito Juárez", "Morelos", "Hidalgo", "Juárez", "Zaragoza", "Santa María", "San Juan",
        "Guadalupe", "Cuauhtémoc", "Libertad", "Allende", "Independencia", "Ocampo", "Victoria",
        "Progreso", "Tizimín", "Valladolid", "Zapata", "Ixtapa", "Tlalpan", "Peñón", "Ñuñoa"]
TIPOS = ["Colonia", "Fraccionamiento", "Barrio", "Pueblo", "Unidad habitacional", "Ejido", "Rancho"]
WORDS = ["Centro", "San José", "Santa María", "Las Palmas", "Los Pinos", "Jardines", "Francisco I. Madero",
         "Benito Juárez", "Emiliano Zapata", "Revolución", "Las Flores", "México", "Nueva", "Morelos",
         "Industrial", "Reforma", "Lomas", "Del Valle", "La Paz", "El Mirador", "Valle Verde",
         "San Antonio", "San Miguel", "Guadalupe", "Plan de Ayala", "Vista Hermosa", "Residencial",
         "Juárez", "Obrera", "Moderna", "Cuauhtémoc", "Los Álamos", "Peñón", "Chuburná", "Xcalacoco"]
WORDS2 = ["Norte", "Sur", "Oriente", "Poniente", "Real", "Campestre", "del Parque", "de Hidalgo"]
SUFFIX = ["I", "II", "III", "Sección 2", "Etapa 4"]
MERIDA = ["Centro", "García Ginerés", "Itzimná", "Chuburná de Hidalgo", "Montebello", "Francisco de Montejo",
          "Altabrisa", "Montes de Amé", "Santa Ana", "San Ramón Norte", "Pensiones", "Cholul"]


def _blocks(cps, n_mun, first_block=None):
    blocks, start = [], 0
    if first_block:
        blocks.append(cps[:first_block])
        start, n_mun = first_block, n_mun - 1
    rest = cps[start:]
    size = max(1, -(-len(rest) // max(1, n_mun)))
    for i in range(0, len(rest), size):
        blocks.append(rest[i:i + size])
    return blocks


def _name(rnd):
    s = rnd.choice(WORDS)
    if rnd.random() < 0.4:
        s += " " + rnd.choice(WORDS2)
    if rnd.random() < 0.25:
        s += " " + rnd.choice(SUFFIX)
    return s


def generate_lines(n_rows=150000, seed=42, dirty=False):
    rnd = random.Random(seed)
    total = sum(b - a + 1 for _, a, b in STATES)
    lines = [HEADER_NOTE, HEADER]
    uid = 0
    for si, (state, a, b) in enumerate(STATES, 1):
        quota = max(40, n_rows * (b - a + 1) // total)
        lo, hi = a * 1000, min(99999, b * 1000 + 999)
        cps = set(rnd.sample(range(lo, hi + 1), min(max(8, quota // 3), hi - lo + 1)))
        yuc = state == "Yucatán"
        if yuc:
            cps |= set(range(97000, 97300))      # garantiza el rango del ejemplo del enunciado
        cps = sorted(cps)
        blocks = _blocks(cps, max(2, len(cps) // 150), 300 if yuc else None)
        used = set()
        for bi, block in enumerate(blocks):
            base = "Mérida" if (yuc and bi == 0) else MUNI[(bi + si * 3) % len(MUNI)]
            name, k = base, 1
            while name in used:
                k += 1
                name = "%s %d" % (base, k)
            used.add(name)
            for cp in block:
                for _ in range(rnd.choice([1, 1, 2, 3, 3, 4, 5, 6])):
                    uid += 1
                    asenta = rnd.choice(MERIDA) if (yuc and bi == 0 and rnd.random() < 0.15) else _name(rnd)
                    lines.append("|".join([
                        "%05d" % cp, asenta, rnd.choice(TIPOS), name, state,
                        name if rnd.random() < 0.3 else "", "%05d" % block[0], "%02d" % si, "",
                        "%05d" % block[0], "09", "%03d" % (bi + 1), str(uid),
                        rnd.choice(["Urbano", "Rural"]), ""]))
    if dirty:
        out = lines[:2]
        for line in lines[2:]:
            r = rnd.random()
            if r < 0.02:
                out.extend([line, line])                              # duplicado exacto
            elif r < 0.025:
                out.append("|".join(line.split("|")[:3]))             # fila truncada
            elif r < 0.03:
                out.append("ABCDE" + line[5:])                        # CP no numérico
            elif r < 0.033:
                p = line.split("|")
                p[1] = ""
                out.append("|".join(p))                               # colonia vacía
            elif r < 0.043:
                p = line.split("|")
                p[1] = "  " + p[1].upper() + " "                      # espacios y MAYÚSCULAS
                out.append("|".join(p))
            else:
                out.append(line)
        lines = out
    return lines


def write_catalog(path, n_rows=150000, seed=42, dirty=False):
    lines = generate_lines(n_rows, seed, dirty)
    with open(path, "w", encoding="latin-1", errors="replace", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    return len(lines) - 2
