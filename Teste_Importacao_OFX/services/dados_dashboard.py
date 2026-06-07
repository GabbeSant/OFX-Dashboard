from services.database import conectar_banco

# ─── COMO FUNCIONA A COMUNICAÇÃO COM O BANCO DE DADOS ────────────────────────
#
# conectar_banco()
#   Abre a conexão com o arquivo do banco SQLite. É como "abrir o programa"
#   do banco antes de poder fazer qualquer coisa.
#
# conexao.cursor()
#   O cursor é o "caneta" que escreve e lê no banco. Toda query (consulta SQL)
#   é enviada através do cursor. Uma conexão pode ter vários cursores, mas aqui
#   usamos um só por vez.
#
# cursor.execute("SQL aqui")
#   Envia uma query SQL para o banco executar. Ainda não retorna nada —
#   só dispara o comando. O resultado fica "guardado" no cursor, esperando
#   ser lido pelo fetchone() ou fetchall().
#
# cursor.fetchone()
#   Lê UMA linha do resultado da query. Retorna uma tupla como (valor,),
#   então usamos [0] para pegar o primeiro (e único) item.
#   Se não houver resultado, retorna None.
#
# cursor.fetchall()
#   Lê TODAS as linhas do resultado de uma vez e retorna uma lista de tuplas.
#   Cada tupla é uma linha da tabela. Ex: [('Alimentação', 350.0), ('Lazer', 120.0)]
#
# conexao.close()
#   Fecha a conexão com o banco. Importante sempre fechar ao terminar
#   para liberar o arquivo e evitar travamentos.
#
# conexao.commit()
#   Confirma as alterações feitas no banco (INSERT, UPDATE, DELETE).
#   Sem o commit(), as mudanças são descartadas quando a conexão fechar.
#
# ─────────────────────────────────────────────────────────────────────────────


def obter_resumo():
    """Retorna receita total, despesa total e saldo atual."""
    conexao = conectar_banco()
    cursor = conexao.cursor()  # cria o cursor para enviar queries

    # Soma todas as entradas (valores positivos)
    cursor.execute("SELECT SUM(valor) FROM transacoes WHERE tipo = 'Entrada'")
    receita = cursor.fetchone()[0] or 0.0  # fetchone() lê a única linha retornada; [0] pega o valor

    # Soma todas as saídas (valores negativos, por isso usa ABS para virar positivo)
    cursor.execute("SELECT SUM(ABS(valor)) FROM transacoes WHERE tipo = 'Saída'")
    despesa = cursor.fetchone()[0] or 0.0  # se não houver saídas, SUM retorna None → usa 0

    conexao.close()  # fecha a conexão com o banco

    return {
        'receita': float(receita),
        'despesa': float(despesa),
        'saldo': float(receita) - float(despesa),
    }


def gastos_por_categoria():
    """Retorna lista de {categoria, total} apenas para despesas."""
    conexao = conectar_banco()
    cursor = conexao.cursor()

    # Busca o total gasto em cada categoria, do maior para o menor
    cursor.execute("""
        SELECT categorias.nome_categoria, SUM(ABS(transacoes.valor))
        FROM transacoes
        JOIN categorias ON transacoes.id_categoria = categorias.id_categoria
        WHERE transacoes.tipo = 'Saída'
        GROUP BY categorias.nome_categoria
        ORDER BY SUM(ABS(transacoes.valor)) DESC;
    """)

    resultado = []
    for linha in cursor.fetchall():  # fetchall() retorna todas as linhas de uma vez como lista
        # linha[0] = nome da categoria, linha[1] = total gasto
        resultado.append({'categoria': linha[0], 'total': float(linha[1])})

    conexao.close()
    return resultado


def evolucao_saldo():
    """Retorna listas de datas e saldo acumulado ao longo do tempo."""
    conexao = conectar_banco()
    cursor = conexao.cursor()

    # Busca o total movimentado em cada dia, ordenado do mais antigo ao mais recente
    cursor.execute("""
        SELECT data_transacao, SUM(valor)
        FROM transacoes
        WHERE data_transacao IS NOT NULL
        GROUP BY data_transacao
        ORDER BY data_transacao
    """)

    datas = []
    saldos = []
    acumulado = 0.0

    for linha in cursor.fetchall():  # percorre cada linha (dia) do resultado
        data = linha[0]              # linha[0] = data do dia
        total_do_dia = float(linha[1])  # linha[1] = soma dos valores daquele dia

        acumulado += total_do_dia    # adiciona o dia ao saldo acumulado

        datas.append(data)
        saldos.append(round(acumulado, 2))

    conexao.close()
    return {'datas': datas, 'saldos': saldos}


def receitas_vs_despesas_mensal():
    """Retorna dados mensais de receitas e despesas para o gráfico de barras."""
    conexao = conectar_banco()
    cursor = conexao.cursor()

    # Busca receitas agrupadas por mês (formato YYYY-MM, ex: '2024-03')
    cursor.execute("""
        SELECT strftime('%Y-%m', data_transacao), SUM(valor)
        FROM transacoes
        WHERE tipo = 'Entrada' AND data_transacao IS NOT NULL
        GROUP BY strftime('%Y-%m', data_transacao)
        ORDER BY strftime('%Y-%m', data_transacao)
    """)
    receitas_por_mes = {}
    for linha in cursor.fetchall():  # cada linha = (mês, total)
        receitas_por_mes[linha[0]] = float(linha[1])

    # Busca despesas agrupadas por mês (reutiliza o mesmo cursor com outro execute)
    cursor.execute("""
        SELECT strftime('%Y-%m', data_transacao), SUM(ABS(valor))
        FROM transacoes
        WHERE tipo = 'Saída' AND data_transacao IS NOT NULL
        GROUP BY strftime('%Y-%m', data_transacao)
        ORDER BY strftime('%Y-%m', data_transacao)
    """)
    despesas_por_mes = {}
    for linha in cursor.fetchall():
        despesas_por_mes[linha[0]] = float(linha[1])

    conexao.close()

    # Junta todos os meses que aparecem em receitas ou despesas e ordena
    todos_os_meses = sorted(set(list(receitas_por_mes.keys()) + list(despesas_por_mes.keys())))

    meses = []
    receitas = []
    despesas = []

    for mes in todos_os_meses:
        meses.append(mes)
        receitas.append(receitas_por_mes.get(mes, 0.0))  # 0 se não houver receita naquele mês
        despesas.append(despesas_por_mes.get(mes, 0.0))  # 0 se não houver despesa naquele mês

    return {'meses': meses, 'receitas': receitas, 'despesas': despesas}


def obter_orcamento():
    """Retorna o orçamento mensal salvo, ou 0 se não foi definido ainda."""
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("SELECT valor FROM configuracoes WHERE chave = 'orcamento_mensal'")
    linha = cursor.fetchone()  # espera no máximo uma linha (a chave é única)

    conexao.close()

    if linha:
        return float(linha[0])  # linha[0] = coluna 'valor'
    return 0.0  # retorna 0 se a chave ainda não existir no banco


def definir_orcamento(valor):
    """Salva ou atualiza o orçamento mensal no banco."""
    conexao = conectar_banco()
    cursor = conexao.cursor()

    # INSERT OR REPLACE: insere se não existir, atualiza se já existir
    cursor.execute(
        "INSERT OR REPLACE INTO configuracoes (chave, valor) VALUES ('orcamento_mensal', ?)",
        (str(valor),)
    )

    conexao.commit()  # sem o commit(), a gravação é descartada ao fechar a conexão
    conexao.close()
