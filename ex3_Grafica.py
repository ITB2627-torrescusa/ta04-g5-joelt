import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

#Definicion localizar_archivo:
def localizar_archivo(nombre: str) -> Path:
    ruta = Path(nombre)
    if ruta.is_file(): return ruta
    for p in Path(__file__).resolve().parents:
        if (p / nombre).is_file(): return p / nombre
    encontrado = next(Path.home().rglob(nombre), None)
    if encontrado: return encontrado
    raise FileNotFoundError(f"No encuentro {nombre}")

# ==========================================
# LA FRONTERA (Filtro Intacto)
# ==========================================
def es_texto_basura(texto: str) -> bool:
    if not texto or not texto.strip():
        return True
        
    t = texto.lower().strip()

    # 1. EMOJIS Y CARACTERES RAROS
    letras_numeros = len(re.findall(r'[a-z0-9áéíóúàèòïüñç]', t))
    if letras_numeros < (len(t) * 0.5): return True

    # 2. DIBUJITOS ASCII
    if re.search(r'[-_=+|*\\/<>]{4,}', t): return True

    # 3. BINARIOS Y HASHES
    if re.fullmatch(r'[01\s]+', t): return True 
    if re.search(r'\b[01]{8,}\b', t): return True 
    if re.search(r'\b[0-9a-f]{10,}\b', t): return True 

    # 4. APORREOS DE TECLADO
    if re.search(r'(.)\1{4,}', t): return True 
    if re.search(r'[bcdfghjklmnpqrstvwxyz]{6,}', t): return True 

    # 5. PALABRAS MUTANTES
    for palabra in t.split():
        if len(palabra) >= 6 and not any(v in palabra for v in 'aeiouáéíóúàèòïü'):
            return True

    # 6. DICCIONARIO DE LA BASURA
    basura = {
        "prueba", "test", "hola", "asdf", "qwerty", "zxcv", "patata", "ok", 
        "ns", "nada", "xd", "lol", "jaja", "jeje", "buenas", "adios", "si", "no",
        "ayuda", "help", "123", "1234", "12345", "a", "b", "c", "x", "d", "nooo", "siii",
        "ola", "lorem", "ipsum"
    }
    
    palabras_limpias = re.findall(r'\b[a-zà-ÿ]{2,}\b', t)
    palabras_reales = [p for p in palabras_limpias if p not in basura]
    
    # 7. EL JUICIO FINAL
    if len(palabras_reales) < 2:
        return True

    return False

# ==========================================
# PROCESAMIENTO Y GRÁFICOS SOFISTICADOS
# ==========================================
def generar_graficos(tipos_equipamiento: dict, longitudes_validos: list, longitudes_descartados: list):
    """Genera las gráficas basándose en las imágenes de referencia del usuario."""
    
    # Usamos un estilo que nos da la cuadrícula (grid) similar a la referencia del histograma
    plt.style.use('bmh')
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
    fig.canvas.manager.set_window_title('Análisis de Incidencias')

    # --- 1. GRÁFICA CIRCULAR (Estilo Separado / Exploded) ---
    # Cogemos los 6 tipos de equipamiento más frecuentes para que no se sature
    top_tipos = sorted(tipos_equipamiento.items(), key=lambda x: x[1], reverse=True)[:6]
    labels = [t[0] for t in top_tipos]
    sizes = [t[1] for t in top_tipos]
    
    # Aplicamos el efecto de separación a TODAS las porciones (como en tu imagen)
    explode = [0.1] * len(sizes) 
    
    ax1.pie(sizes, explode=explode, labels=labels, autopct='%1.2f%%', 
            startangle=90, textprops={'fontsize': 10}, 
            colors=['#1abc9c', '#3498db', '#34495e', '#e74c3c', '#9b59b6', '#f1c40f'])
    ax1.set_title("Gráfica Circular\n(Afectación por Equipamiento)", fontsize=14, pad=20)

    # --- 2. HISTOGRAMA (Estilo Superpuesto con Transparencia) ---
    # Agrupamos los datos en rangos similares, limitando a 300 caracteres para no deformar la gráfica
    bins = np.linspace(0, 300, 45)
    
    # Color verde oliva y rojo frambuesa con alpha (transparencia) para ver superposiciones
    ax2.hist(longitudes_validos, bins=bins, alpha=0.75, label='Válidas', color='#558b2f')
    ax2.hist(longitudes_descartados, bins=bins, alpha=0.75, label='Descartadas', color='#c62828')
    
    ax2.set_title("HISTOGRAMA\n(Distribución de longitud del texto)", fontsize=14, pad=20)
    ax2.set_xlabel("X (Número de caracteres)", fontsize=12)
    ax2.set_ylabel("Frecuencia", fontsize=12)
    ax2.legend(loc='upper right')
    ax2.grid(True, linestyle='--', alpha=0.6)

    plt.tight_layout(pad=3.0)
    plt.show() # Abre la ventana interactiva con las herramientas abajo

def procesar_incidencias(entrada: str, salida: str):
    print("\n>>> PROCESANDO INCIDENCIAS...")
    
    try:
        ruta_in = localizar_archivo(entrada)
    except FileNotFoundError as e:
        sys.exit(f"Error: {e}")

    tree = ET.parse(ruta_in)
    root = tree.getroot()
    nuevo_root = ET.Element(root.tag, root.attrib)

    total = 0
    descartados = 0
    validos = 0

    # Variables para almacenar datos para las gráficas
    tipos_equipamiento = {}
    longitudes_validos = []
    longitudes_descartados = []

    for registro in root.findall("Registro"):
        total += 1
        elem_desc = registro.find("Explica_tu_incidencia")
        texto = elem_desc.text if elem_desc is not None else ""
        
        # Filtro estricto
        if es_texto_basura(texto):
            descartados += 1
            longitudes_descartados.append(len(texto) if texto else 0)
            continue
            
        # Limpieza de espacios extra
        if elem_desc is not None and elem_desc.text:
            elem_desc.text = re.sub(r'\s+', ' ', elem_desc.text.strip())

        # Recolección de datos válidos para las gráficas
        longitudes_validos.append(len(elem_desc.text))
        
        elem_tipo = registro.find("Tipus_de_equipament_afectat")
        tipo = elem_tipo.text.strip() if (elem_tipo is not None and elem_tipo.text) else "Sin Especificar"
        tipos_equipamiento[tipo] = tipos_equipamiento.get(tipo, 0) + 1

        nuevo_root.append(registro)
        validos += 1

    # Indentar y guardar XML
    ET.indent(tree, space="  ", level=0)
    nuevo_tree = ET.ElementTree(nuevo_root)
    nuevo_tree.write(salida, encoding="utf-8", xml_declaration=True)
    
    print("=" * 45)
    print("✅ RESULTADOS DEL FILTRADO")
    print("=" * 45)
    print(f"Total registros analizados    : {total}")
    print(f"Registros Filtrados (Anómalos): {descartados}")
    print(f"Registros Válidos (Exportados): {validos}")
    print("=" * 45)
    print(f"Archivo generado: {salida}")
    print(">>> Abriendo panel gráfico de resultados...\n")

    # Llamar al motor gráfico
    generar_graficos(tipos_equipamiento, longitudes_validos, longitudes_descartados)


if __name__ == "__main__":
    nombre_in = sys.argv[1] if len(sys.argv) > 1 else "incidencies.xml"
    nombre_out = sys.argv[2] if len(sys.argv) > 2 else "incidencies_netes.xml"
    
    procesar_incidencias(nombre_in, nombre_out)