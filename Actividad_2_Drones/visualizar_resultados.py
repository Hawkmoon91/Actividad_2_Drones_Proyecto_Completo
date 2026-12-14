"""Genera el panel desde los resultados guardados, sin repetir búsquedas.

Uso: python visualizar_resultados.py
Abrir results/panel_resultados.html con el navegador.
"""
import argparse
from pathlib import Path
from common.dashboard import build_dashboard

ROOT=Path(__file__).resolve().parent


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results',default=str(ROOT/'results'))
    ap.add_argument('--instances',nargs='+',help='Instancias JSON; por defecto, instances/N*.json.')
    ap.add_argument('--output',help='Destino HTML; por defecto, results/panel_resultados.html.')
    ap.add_argument('--live', action='store_true', help='Actualizar el navegador cuando cambien los datos')
    args=ap.parse_args()
    paths=args.instances or sorted((ROOT/'instances').glob('N*.json'))
    if args.live:
        from common.live import serve
        return serve(Path(args.results), paths, args.output)
    output=build_dashboard(args.results,paths,args.output)
    print(f'Panel listo: {output.resolve()}')
    print('Ábrelo con doble clic o con tu navegador. No necesita conexión ni servidor.')


if __name__=='__main__':
    main()
