# =============================================================================
# BACKEND - Módulo de dados para Relatório Semanal de Qualidade
# =============================================================================
# Funções de conexão ao EQM, processamento de OS, e gestão de PCM.
# =============================================================================

try:
    import psycopg2
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False

import pandas as pd
import numpy as np
import datetime
import os
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# =============================================================================
# CONFIGURAÇÃO DO BANCO DE DADOS
# =============================================================================
DB_CONFIG = {
    'database': 'DB_EQM_BI_ENERGIMP',
    'user': 'bi_energimp',
    'password': 'C53BVUYFHCXJD8LUXE5UJYJ8',
    'host': '10.51.1.150',
    'port': 5432
}

# =============================================================================
# MAPEAMENTO DE PARQUES E REGIONAIS
# =============================================================================
PARQUES_POR_REGIONAL = {
    'AGD': ['AMP', 'AQB', 'CAS', 'CBO', 'CRA', 'SAL'],
    'BJS': ['BJS', 'PUL', 'RDO', 'STO'],
    'CE':  ['BUR', 'CAJ', 'COQ', 'MOR', 'QXB'],
}

PARQUES_INFO = {
    'AMP': {'qtd_maq': 15, 'regional': 'AGD'}, 'AQB': {'qtd_maq': 20, 'regional': 'AGD'},
    'BJS': {'qtd_maq': 20, 'regional': 'BJS'}, 'BUR': {'qtd_maq': 20, 'regional': 'CE'},
    'CAJ': {'qtd_maq': 20, 'regional': 'CE'},  'CAS': {'qtd_maq': 4,  'regional': 'AGD'},
    'CBO': {'qtd_maq': 7,  'regional': 'AGD'}, 'COQ': {'qtd_maq': 18, 'regional': 'CE'},
    'CRA': {'qtd_maq': 20, 'regional': 'AGD'}, 'MOR': {'qtd_maq': 19, 'regional': 'CE'},
    'PUL': {'qtd_maq': 20, 'regional': 'BJS'}, 'QXB': {'qtd_maq': 17, 'regional': 'CE'},
    'RDO': {'qtd_maq': 20, 'regional': 'BJS'}, 'SAL': {'qtd_maq': 20, 'regional': 'AGD'},
    'STO': {'qtd_maq': 2,  'regional': 'BJS'},
}

TODOS_PARQUES = sorted(PARQUES_INFO.keys())

AUDITORIA_KEYWORDS = ['AUDITORIA']

# Componentes que formam uma inspeção completa de turbina.
# Regra de negócio: 5 OS (uma por componente) na mesma turbina e do mesmo
# tipo de esquema = 1 atividade. Conjuntos incompletos também contam 1.
COMPONENTES_WTG = {'CONVERSOR', 'GERADOR', 'NACELLE', 'SISTEMA PITCH', 'TORRE WTG'}
OS_POR_ATIVIDADE = len(COMPONENTES_WTG)

CORES_REGIONAL = {
    'AGD': '#1565C0',
    'CE':  '#E65100',
    'BJS': '#2E7D32',
    'OUTROS': '#757575'
}

TIPOS_ATIVIDADE_PADRAO = [
    'INSPEÇÃO VISUAL INTERNA (WTG)',
    'INSPEÇÃO VISUAL EXTERNA (WTG)',
    'MANUTENÇÃO PREVENTIVA',
    'AUDITORIA DE FERRAMENTAS',
    'AVALIAÇÃO DE EQUIPE',
    'OUTRO',
]


# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================
def equipe_grupo(cod_equipe):
    """Mapeia código de equipe para grupo regional."""
    cod = str(cod_equipe).upper()
    if 'CE' in cod:
        return 'CE'
    elif 'BJS' in cod:
        return 'BJS'
    elif 'AGD' in cod:
        return 'AGD'
    else:
        return 'OUTROS'


def obter_semana_atual():
    """Retorna informações da semana atual."""
    hoje = datetime.date.today()
    semana_num = hoje.isocalendar()[1]
    inicio = hoje - datetime.timedelta(days=hoje.weekday())
    fim = inicio + datetime.timedelta(days=6)
    return {
        'semana_num': semana_num,
        'ano': hoje.year,
        'inicio': inicio,
        'fim': fim,
        'periodo': f"{inicio.strftime('%d/%m')} a {fim.strftime('%d/%m/%Y')}",
        'label': f"{hoje.year}-S{str(semana_num).zfill(2)}"
    }


def obter_tipos_atividade():
    """Retorna tipos de atividade conhecidos (do Excel ou padrão)."""
    filepath = os.path.join(BASE_DIR, 'Resumo_Atividades_Qualidade_2026.xlsx')
    if os.path.exists(filepath):
        try:
            df = pd.read_excel(filepath)
            return sorted(df['desc_esquema'].dropna().unique().tolist())
        except Exception:
            pass
    return TIPOS_ATIVIDADE_PADRAO


# =============================================================================
# CONEXÃO COM BANCO DE DADOS EQM
# =============================================================================
def testar_conexao():
    """Testa conexão com o banco EQM. Retorna (sucesso, mensagem)."""
    if not HAS_PSYCOPG2:
        return False, "Driver psycopg2 não disponível (ambiente cloud)"
    try:
        conn = psycopg2.connect(**DB_CONFIG, connect_timeout=5)
        conn.close()
        return True, "Conexão estabelecida com sucesso"
    except Exception as e:
        return False, f"Erro: {str(e)}"


def consultar_eqm(sql):
    """Executa consulta SQL no banco EQM."""
    if not HAS_PSYCOPG2:
        raise RuntimeError("Driver psycopg2 não disponível (ambiente cloud)")
    conn = psycopg2.connect(**DB_CONFIG, connect_timeout=10)
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        resultado = cursor.fetchall()
        colunas = [desc[0] for desc in cursor.description]
        return pd.DataFrame(resultado, columns=colunas) if resultado else pd.DataFrame()
    finally:
        conn.close()


def buscar_os_wtg(data_inicio, data_fim):
    """Busca OS de WTG executadas no período."""
    t1 = data_inicio.strftime('%Y-%m-%d') if not isinstance(data_inicio, str) else data_inicio
    t2 = data_fim.strftime('%Y-%m-%d') if not isinstance(data_fim, str) else data_fim

    sql = f"""SELECT
        A.cod_os,
        A.desc_numero_os,
        A.cod_equipe,
        A.cod_especie,
        A.cod_esquema,
        F.desc_esquema,
        E.desc_especie,
        right(A.cod_instalacao, 3) || '-' || right(D.desc_localizacao, 2) as aerogerador,
        A.data_inicio_exec,
        A.data_fim_exec
    FROM "EQM_BI_ENERGIMP".bi_osexec A
    LEFT JOIN "EQM_BI_ENERGIMP".bi_especie E ON E.cod_especie = A.cod_especie
    LEFT JOIN "EQM_BI_ENERGIMP".bi_esquema F ON F.cod_esquema = A.cod_esquema
    LEFT JOIN "EQM_BI_ENERGIMP".bi_ativo D ON A.cod_ativo = D.cod_ativo
    WHERE A.data_inicio_exec >= '{t1}' AND A.data_inicio_exec <= '{t2}'
    AND A.os_fechada = 'Sim' AND A.desc_estado = 'EXECUTADA'
    AND A.desc_numero_os LIKE '%QLW%'
    ORDER BY A.data_inicio_exec"""

    return consultar_eqm(sql)


# =============================================================================
# PROCESSAMENTO DE DADOS
# =============================================================================
def processar_dados_qualidade(df_raw):
    """Processa OS brutas em tabela de atividades de qualidade."""
    os_qlw = df_raw[df_raw['desc_numero_os'].str.contains('QLW', na=False)].copy()
    os_qlw['grupo_equipe'] = os_qlw['cod_equipe'].apply(equipe_grupo)

    # Preencher valores nulos nas colunas de agrupamento para evitar descarte silencioso no groupby
    os_qlw['aerogerador']  = os_qlw['aerogerador'].fillna('N/D')
    os_qlw['desc_especie'] = os_qlw['desc_especie'].fillna('N/D')
    os_qlw['desc_esquema'] = os_qlw['desc_esquema'].fillna('N/D')

    tabela = os_qlw.groupby(
        ['grupo_equipe', 'data_inicio_exec', 'data_fim_exec', 'aerogerador', 'desc_especie', 'desc_esquema'],
        dropna=False
    ).size().reset_index(name='quantidade')

    return tabela


def _adicionar_campos_semana(df, col_data='data_inicio_exec'):
    """Deriva semana_num, ano_semana e periodo_semana a partir de col_data."""
    datas = df[col_data]
    iso = datas.dt.isocalendar()
    df['semana_num'] = iso.week.astype(int)
    df['ano_semana'] = iso.year.astype(str) + '-S' + df['semana_num'].astype(str).str.zfill(2)
    inicio = datas.dt.normalize() - pd.to_timedelta(datas.dt.dayofweek, unit='D')
    fim = inicio + pd.Timedelta(days=6)
    df['periodo_semana'] = inicio.dt.strftime('%d/%m') + ' a ' + fim.dt.strftime('%d/%m/%Y')
    return df


def _atribuir_ciclos(df_comp):
    """
    Numera os ciclos de inspeção de cada (aerogerador, desc_esquema).

    As OS são percorridas em ordem cronológica; um novo ciclo começa quando
    um componente se repete ou quando o ciclo atual já tem OS_POR_ATIVIDADE
    componentes. Ex.: MPP1 (semestral) com 10 OS na turbina = 2 ciclos.
    """
    df_comp = df_comp.sort_values(
        ['aerogerador', 'desc_esquema', 'data_inicio_exec', 'especie_norm']
    ).copy()
    ciclos = []
    chave_atual, ciclo, vistos = None, 0, set()
    for chave, especie in zip(
        zip(df_comp['aerogerador'], df_comp['desc_esquema']), df_comp['especie_norm']
    ):
        if chave != chave_atual:
            chave_atual, ciclo, vistos = chave, 1, set()
        elif especie in vistos or len(vistos) >= OS_POR_ATIVIDADE:
            ciclo, vistos = ciclo + 1, set()
        vistos.add(especie)
        ciclos.append(ciclo)
    df_comp['ciclo'] = ciclos
    return df_comp


def _agrupar_atividades_turbina(df_turbinas):
    """
    Converte OS de turbina em atividades.

    - Tipos de inspeção por componente (Conversor, Gerador, Nacelle,
      Sistema Pitch, Torre WTG): cada ciclo de até 5 OS = 1 atividade,
      completo ou não. A data da atividade (data_inicio_exec) é a da
      ÚLTIMA OS do ciclo (conclusão); data_primeira_os guarda o início.
    - Demais tipos (APR, ensaio, etc.): 1 atividade por
      turbina + tipo + data/hora de execução (comportamento anterior).
    """
    df_turbinas = df_turbinas.copy()
    df_turbinas['especie_norm'] = df_turbinas['desc_especie'].astype(str).str.upper().str.strip()
    eh_comp = df_turbinas['especie_norm'].isin(COMPONENTES_WTG)

    partes = []

    df_comp = df_turbinas[eh_comp]
    if not df_comp.empty:
        df_comp = _atribuir_ciclos(df_comp)
        ativ_comp = df_comp.groupby(
            ['aerogerador', 'parque', 'desc_esquema', 'ciclo'], dropna=False
        ).agg(
            grupo_equipe=('grupo_equipe', 'last'),
            data_primeira_os=('data_inicio_exec', 'min'),
            data_inicio_exec=('data_inicio_exec', 'max'),
            qtd_os=('quantidade', 'sum'),
            qtd_componentes=('especie_norm', 'nunique'),
            componentes=('desc_especie', lambda x: ', '.join(sorted(x.unique()))),
        ).reset_index()
        ativ_comp['status'] = np.where(
            ativ_comp['qtd_componentes'] >= OS_POR_ATIVIDADE, 'Completa', 'Incompleta'
        )
        partes.append(ativ_comp.drop(columns='ciclo'))

    df_outros = df_turbinas[~eh_comp]
    if not df_outros.empty:
        ativ_outros = df_outros.groupby(
            ['grupo_equipe', 'data_inicio_exec', 'aerogerador', 'parque', 'desc_esquema'],
            dropna=False
        ).agg(
            qtd_os=('quantidade', 'sum'),
            qtd_componentes=('especie_norm', 'nunique'),
            componentes=('desc_especie', lambda x: ', '.join(sorted(x.unique()))),
        ).reset_index()
        ativ_outros['data_primeira_os'] = ativ_outros['data_inicio_exec']
        ativ_outros['status'] = 'N/A'
        partes.append(ativ_outros)

    ativ = pd.concat(partes, ignore_index=True)
    ativ = _adicionar_campos_semana(ativ)
    colunas = ['grupo_equipe', 'data_inicio_exec', 'data_primeira_os', 'aerogerador', 'parque',
               'desc_esquema', 'ano_semana', 'semana_num', 'periodo_semana',
               'qtd_os', 'qtd_componentes', 'status', 'componentes']
    return ativ[colunas].sort_values(['data_inicio_exec', 'aerogerador']).reset_index(drop=True)


def processar_atividades(df):
    """
    Processa dados em atividades semanais.
    Retorna (ativ_turbinas, ativ_auditorias, ativ_avaliacoes).

    Definição de Atividade em Turbina:
        Inspeções por componente: 5 OS (Conversor, Gerador, Nacelle,
        Sistema Pitch, Torre WTG) na mesma turbina e no mesmo tipo de
        esquema = 1 atividade, mesmo que executadas em dias diferentes.
        Conjuntos incompletos contam como 1 atividade (status 'Incompleta').
        A atividade é contabilizada na semana da última OS (conclusão).
        Demais tipos: 1 atividade por turbina + tipo + data/hora.

    IMPORTANTE: passe a base completa (não filtrada por período) e filtre
    ativ_turbinas depois pela data_inicio_exec; caso contrário, um ciclo
    iniciado antes do período seria contado como uma atividade nova.
    """
    df = df.copy()
    df['data_inicio_exec'] = pd.to_datetime(df['data_inicio_exec'])
    if 'data_fim_exec' in df.columns:
        df['data_fim_exec'] = pd.to_datetime(df['data_fim_exec'])

    df['parque'] = df['aerogerador'].str[:3]
    df = _adicionar_campos_semana(df)

    def eh_auditoria(desc):
        if pd.isna(desc):
            return False
        return any(kw in str(desc).upper() for kw in AUDITORIA_KEYWORDS)

    df['eh_auditoria'] = df['desc_esquema'].apply(eh_auditoria)
    df['eh_avaliacao'] = df['desc_esquema'].str.upper().str.contains('AVALIA', na=False)

    df_turbinas = df[~df['eh_auditoria'] & ~df['eh_avaliacao']].copy()
    df_auditorias = df[df['eh_auditoria']].copy()
    df_avaliacoes = df[df['eh_avaliacao']].copy()

    # Agrupar atividades em turbinas
    if not df_turbinas.empty:
        ativ_turbinas = _agrupar_atividades_turbina(df_turbinas)
    else:
        ativ_turbinas = pd.DataFrame()

    # Agrupar auditorias
    if not df_auditorias.empty:
        ativ_auditorias = df_auditorias.groupby(
            ['grupo_equipe', 'ano_semana', 'semana_num', 'periodo_semana'],
            dropna=False
        ).agg(
            ferramentas_auditadas=('aerogerador', 'nunique'),
            qtd_os=('quantidade', 'sum'),
            desc_esquema=('desc_esquema', 'first')
        ).reset_index()
    else:
        ativ_auditorias = pd.DataFrame()

    # Agrupar avaliações de equipe (antes invisíveis)
    if not df_avaliacoes.empty:
        ativ_avaliacoes = df_avaliacoes.groupby(
            ['grupo_equipe', 'ano_semana', 'semana_num', 'periodo_semana'],
            dropna=False
        ).agg(
            qtd_avaliacoes=('quantidade', 'sum'),
            desc_esquema=('desc_esquema', 'first')
        ).reset_index()
    else:
        ativ_avaliacoes = pd.DataFrame()

    return ativ_turbinas, ativ_auditorias, ativ_avaliacoes


# =============================================================================
# COBERTURA DE PARQUES
# =============================================================================
def calcular_cobertura_parques(ativ_turbinas):
    """
    Calcula % de cobertura de máquinas por parque.
    Retorna DataFrame com [Parque, Regional, Maq_Total, Maq_Atendidas, Cobertura_%].
    """
    if ativ_turbinas is None or ativ_turbinas.empty:
        return pd.DataFrame()

    atendidas = ativ_turbinas.groupby('parque')['aerogerador'].nunique().reset_index()
    atendidas.columns = ['Parque', 'Maq_Atendidas']

    rows = []
    for parque, info in PARQUES_INFO.items():
        total = info['qtd_maq']
        regional = info['regional']
        atend_row = atendidas[atendidas['Parque'] == parque]
        atend = int(atend_row['Maq_Atendidas'].iloc[0]) if not atend_row.empty else 0
        cobertura = round(atend / total * 100, 1) if total > 0 else 0.0
        rows.append({
            'Parque': parque,
            'Regional': regional,
            'Maq_Total': total,
            'Maq_Atendidas': atend,
            'Cobertura_%': cobertura,
        })

    df_cob = pd.DataFrame(rows).sort_values(['Regional', 'Parque'])
    return df_cob


def calcular_cobertura_regional(ativ_turbinas):
    """
    Calcula % de cobertura de máquinas por regional.
    Retorna DataFrame com [Regional, Maq_Total, Maq_Atendidas, Cobertura_%].
    """
    df_parques = calcular_cobertura_parques(ativ_turbinas)
    if df_parques.empty:
        return pd.DataFrame()

    df_reg = df_parques.groupby('Regional').agg(
        Maq_Total=('Maq_Total', 'sum'),
        Maq_Atendidas=('Maq_Atendidas', 'sum'),
    ).reset_index()
    df_reg['Cobertura_%'] = (df_reg['Maq_Atendidas'] / df_reg['Maq_Total'] * 100).round(1)
    return df_reg.sort_values('Regional')


# =============================================================================
# COMPARAÇÃO PCM × EXECUTADO
# =============================================================================
def comparar_pcm_executado(pcm_atividades, ativ_turbinas):
    """
    Cruza atividades PCM planejadas com as executadas no EQM.
    Critério de match: mesmo parque + mesma semana + tipo de atividade similar.
    Retorna DataFrame com status de cada atividade planejada.
    """
    if not pcm_atividades or ativ_turbinas is None or ativ_turbinas.empty:
        return pd.DataFrame()

    resultados = []
    for item in pcm_atividades:
        parque = str(item.get('parque', '')).upper()
        tipo_pcm = str(item.get('tipo_atividade', '')).upper()
        data_prev = str(item.get('data_prevista', ''))

        # Determina semana da data prevista
        try:
            dt = pd.to_datetime(data_prev)
            sn = dt.isocalendar()[1]
            ano = dt.isocalendar()[0]
            label_sem = f'{ano}-S{str(sn).zfill(2)}'
        except Exception:
            label_sem = None

        executado = False
        if label_sem:
            mask = (
                (ativ_turbinas['parque'] == parque) &
                (ativ_turbinas['ano_semana'] == label_sem) &
                (ativ_turbinas['desc_esquema'].str.upper().str.contains(
                    tipo_pcm[:15], na=False
                ))
            )
            executado = bool(mask.any())

        resultados.append({
            'Regional': item.get('regional', '-'),
            'Parque': item.get('parque', '-'),
            'Aerogerador': item.get('aerogerador', '-'),
            'Tipo Planejado': item.get('tipo_atividade', '-'),
            'Data Prevista': data_prev,
            'Responsável': item.get('responsavel', '-'),
            'Executado?': '✅ Sim' if executado else '❌ Não',
        })

    return pd.DataFrame(resultados)


# =============================================================================
# GESTÃO DE FICHEIROS EXCEL
# =============================================================================
def carregar_dados_excel(filepath=None):
    """Carrega dados do Excel existente."""
    if filepath is None:
        filepath = os.path.join(BASE_DIR, 'Resumo_Atividades_Qualidade_2026.xlsx')
    if not os.path.exists(filepath):
        return None
    try:
        return pd.read_excel(filepath)
    except Exception:
        return None


def salvar_dados_excel(df, filepath=None):
    """Salva dados no Excel."""
    if filepath is None:
        filepath = os.path.join(BASE_DIR, 'Resumo_Atividades_Qualidade_2026.xlsx')
    df.to_excel(filepath, index=False)
    return filepath


# =============================================================================
# GESTÃO DE ATIVIDADES PCM (Planejadas)
# =============================================================================
PCM_FILE = os.path.join(BASE_DIR, 'pcm_atividades_semana.json')


def carregar_pcm():
    """Carrega atividades planejadas do arquivo JSON."""
    if os.path.exists(PCM_FILE):
        try:
            with open(PCM_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []
    return []


def salvar_pcm(atividades):
    """Salva atividades planejadas no arquivo JSON."""
    with open(PCM_FILE, 'w', encoding='utf-8') as f:
        json.dump(atividades, f, ensure_ascii=False, indent=2, default=str)


def adicionar_atividade_pcm(regional, parque, aerogerador, tipo, data_prevista, responsavel, observacoes):
    """Adiciona uma atividade planejada."""
    atividades = carregar_pcm()
    atividades.append({
        'id': len(atividades) + 1,
        'regional': regional,
        'parque': parque,
        'aerogerador': aerogerador,
        'tipo_atividade': tipo,
        'data_prevista': str(data_prevista),
        'responsavel': responsavel,
        'observacoes': observacoes,
        'criado_em': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    })
    salvar_pcm(atividades)
    return atividades


def remover_atividade_pcm(indice):
    """Remove atividade por índice."""
    atividades = carregar_pcm()
    if 0 <= indice < len(atividades):
        atividades.pop(indice)
        salvar_pcm(atividades)
    return atividades


def limpar_pcm():
    """Limpa todas as atividades planejadas."""
    salvar_pcm([])
    return []


def pipeline_completo(data_inicio=None, data_fim=None):
    """
    Executa o pipeline completo:
    1. Busca dados do EQM
    2. Processa atividades
    3. Salva Excel
    Retorna (df_dados, ativ_turbinas, ativ_auditorias, mensagem)
    """
    if data_inicio is None:
        data_inicio = pd.to_datetime('2026-01-01')
    if data_fim is None:
        data_fim = datetime.datetime.today()

    try:
        # 1. Buscar dados do banco
        df_raw = buscar_os_wtg(data_inicio, data_fim)
        if df_raw.empty:
            return None, None, None, "Nenhum dado retornado do banco."

        # 2. Processar dados de qualidade
        df_quality = processar_dados_qualidade(df_raw)
        if df_quality.empty:
            return None, None, None, "Nenhuma OS de qualidade (QLW) encontrada."

        # 3. Salvar Excel
        salvar_dados_excel(df_quality)

        # 4. Processar atividades
        ativ_turbinas, ativ_auditorias, ativ_avaliacoes = processar_atividades(df_quality)

        n_aval = int(ativ_avaliacoes['qtd_avaliacoes'].sum()) if not ativ_avaliacoes.empty else 0
        msg = (f"✅ {len(df_quality)} registros processados. "
               f"Turbinas: {len(ativ_turbinas)}, Auditorias: {len(ativ_auditorias)}, "
               f"Avaliações: {n_aval}")

        return df_quality, ativ_turbinas, ativ_auditorias, msg

    except Exception as e:
        return None, None, None, f"❌ Erro: {str(e)}"
