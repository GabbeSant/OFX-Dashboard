# Guia de Aprendizado — Projeto de Importação OFX

Este documento explica **cada conceito, biblioteca e decisão** usados no projeto,
do zero. O objetivo é que você consiga explicar qualquer parte do código para outra
pessoa sem consultar documentação externa.

---

## Sumário

1. [Visão Geral — O que o projeto faz](#1-visão-geral)
2. [Fluxo Completo de Dados](#2-fluxo-completo-de-dados)
3. [Python — Conceitos Usados no Projeto](#3-python--conceitos-usados-no-projeto)
4. [Flask — O Servidor Web](#4-flask--o-servidor-web)
5. [SQLite — O Banco de Dados](#5-sqlite--o-banco-de-dados)
6. [Plotly — A Biblioteca de Gráficos](#6-plotly--a-biblioteca-de-gráficos)
7. [Jinja2 — Os Templates HTML](#7-jinja2--os-templates-html)
8. [Arquivo por Arquivo](#8-arquivo-por-arquivo)
9. [Sugestões de Como Continuar Aprendendo](#9-sugestões-de-como-continuar-aprendendo)

---

## 1. Visão Geral

O projeto é uma **aplicação web** que:

1. Recebe um arquivo `.ofx` (extrato bancário) via upload no navegador
2. Lê e interpreta o arquivo usando a biblioteca `ofxparse`
3. Classifica cada transação em uma categoria (Moradia, Supermercado, etc.)
4. Salva tudo em um banco de dados SQLite local
5. Exibe uma dashboard com gráficos gerados em Python usando Plotly

**Tecnologias:**

| Tecnologia | Para que serve |
|---|---|
| Python | Linguagem principal |
| Flask | Servidor web (recebe requisições HTTP) |
| SQLite | Banco de dados local (arquivo `.db`) |
| ofxparse | Lê arquivos OFX |
| Plotly | Gera gráficos em Python |
| Jinja2 | Motor de templates HTML (vem com o Flask) |

---

## 2. Fluxo Completo de Dados

### Fluxo de Upload (importar OFX)

```
Usuário seleciona arquivo no navegador
        ↓
Navegador envia POST /upload  (HTTP multipart/form-data)
        ↓
Flask recebe a requisição em routes/importacao.py
        ↓
Arquivo é salvo fisicamente em uploads/
        ↓
services/leitor_ofx.py → ofxparse lê o arquivo → devolve objeto Python
        ↓
services/categorizador.py → classifica cada transação por palavras-chave
        ↓
services/salvar_transacoes.py → chama os models
        ↓
models/ → executam INSERT no SQLite via services/database.py
        ↓
Flask redireciona para / com mensagem flash de sucesso
```

### Fluxo da Dashboard

```
Usuário acessa /dashboard no navegador
        ↓
Flask chama routes/dashboard.py → função dashboard()
        ↓
services/dados_dashboard.py → executa SELECTs no SQLite
        ↓
services/graficos.py → recebe os dados → cria figuras Plotly → gera HTML
        ↓
Flask passa tudo para o template dashboard.html
        ↓
Jinja2 monta o HTML final com os gráficos embutidos
        ↓
Navegador recebe o HTML e renderiza a página
```

---

## 3. Python — Conceitos Usados no Projeto

### 3.1 Dicionários (`dict`)

Um dicionário armazena pares **chave: valor**.

```python
# Criando
pessoa = {'nome': 'Ana', 'idade': 25}

# Acessando
print(pessoa['nome'])    # 'Ana'
print(pessoa.get('cpf')) # None  ← não quebra se a chave não existir

# No projeto (dados_dashboard.py):
return {'receita': 1000.0, 'despesa': 500.0, 'saldo': 500.0}
```

**Por que `.get()` e não `['chave']`?**
`['chave']` lança `KeyError` se a chave não existir. `.get('chave')` retorna `None`
(ou um valor padrão que você escolhe). Use `.get()` quando não tem certeza se a chave existe.

```python
dados.get('meses')         # retorna None se não existir
dados.get('meses', [])     # retorna [] se não existir
```

---

### 3.2 Listas e List Comprehensions

Uma lista é uma sequência ordenada de elementos.

```python
# Lista comum
frutas = ['maçã', 'banana', 'uva']

# List comprehension — cria uma lista a partir de outra em uma linha
# Sintaxe: [expressão for variável in iterável]
maiusculas = [f.upper() for f in frutas]
# Resultado: ['MAÇÃ', 'BANANA', 'UVA']

# No projeto (graficos.py):
# dados_categorias = [{'categoria': 'Moradia', 'total': 1200.0}, ...]
labels = [d['categoria'] for d in dados_categorias]
# Resultado: ['Moradia', 'Supermercado', 'Transporte', ...]
values = [d['total'] for d in dados_categorias]
# Resultado: [1200.0, 250.75, 89.90, ...]
```

Sem list comprehension, o mesmo código seria:
```python
labels = []
for d in dados_categorias:
    labels.append(d['categoria'])
```
Ambos funcionam — a list comprehension é apenas mais concisa.

---

### 3.3 Desempacotamento de dicionários com `**`

O operador `**` "abre" um dicionário e passa suas chaves como argumentos nomeados.

```python
config = {'color': 'blue', 'size': 12}

# Sem **
func(color='blue', size=12)

# Com **
func(**config)   # equivalente ao de cima
```

**Mesclando dois dicionários:**
```python
base = {'font': 'Arial', 'bgcolor': 'white'}
extra = {'height': 300, 'width': 500}

resultado = {**base, **extra}
# {'font': 'Arial', 'bgcolor': 'white', 'height': 300, 'width': 500}
```

Se tiver chave repetida, o segundo vence:
```python
{**{'cor': 'azul'}, **{'cor': 'verde'}}
# {'cor': 'verde'}
```

**No projeto (`graficos.py`):**
```python
_LAYOUT_BASE = dict(paper_bgcolor='rgba(0,0,0,0)', ...)

def _layout(**extras):
    return {**_LAYOUT_BASE, **extras}  # mescla o base com as opções do gráfico

fig.update_layout(**_layout(height=310, margin=dict(...)))
# O ** antes de _layout() desempacota o dict retornado como argumentos nomeados
```

---

### 3.4 `**kwargs` em funções

Quando uma função recebe `**nome`, ela captura todos os argumentos nomeados extras
em um dicionário.

```python
def mostrar(**kwargs):
    for chave, valor in kwargs.items():
        print(f'{chave} = {valor}')

mostrar(nome='Ana', idade=25)
# nome = Ana
# idade = 25
```

**No projeto:**
```python
def _layout(**extras):     # extras captura tudo que for passado
    return {**_LAYOUT_BASE, **extras}

_layout(height=310, margin=dict(t=10))
# extras = {'height': 310, 'margin': {...}}
```

---

### 3.5 `try / finally`

O bloco `finally` **sempre executa**, mesmo que ocorra um erro. Usado para garantir
que recursos sejam fechados.

```python
conexao = conectar_banco()
cursor = conexao.cursor()
try:
    # executa as queries
    cursor.execute("SELECT ...")
    return cursor.fetchall()
finally:
    # isto roda SEMPRE — com ou sem erro
    cursor.close()
    conexao.close()
```

Sem o `finally`, se ocorresse um erro no meio da query, a conexão ficaria aberta
para sempre (vazamento de conexão).

---

### 3.6 `try / except`

Captura e trata erros específicos.

```python
try:
    valor = float('abc')   # isso lança ValueError
except ValueError:
    print('Não é um número válido')

# No projeto (routes/dashboard.py):
try:
    valor = float(request.form.get('orcamento', 0))
    if valor < 0:
        raise ValueError          # lança o erro manualmente
    definir_orcamento(valor)
except (ValueError, TypeError):   # captura ambos os tipos de erro
    flash('Valor inválido.', 'erro')
```

`raise ValueError` força um erro artificialmente para reaproveitar o `except`.

---

### 3.7 Expressão condicional (ternário)

```python
# Sintaxe: valor_se_verdadeiro if condição else valor_se_falso
resultado = 'positivo' if numero > 0 else 'negativo'

# No projeto:
cor = '#ef4444' if despesa_total > orcamento else '#0055ff'

max_gauge = (
    max(orcamento * 1.2, despesa_total * 1.1)
    if orcamento > 0
    else max(despesa_total * 1.2, 1000.0)
)
```

---

### 3.8 `next()` com generator expression

```python
# Procura o primeiro item da lista que satisfaz a condição
# Se não encontrar, retorna o valor padrão (0.0 neste caso)
valor = next(
    (float(r['total']) for r in rows if r['mes'] == mes and r['tipo'] == 'Entrada'),
    0.0   # valor padrão se não encontrar nada
)
```

O `for r in rows if condição` é um **generator** — processa um item por vez,
sem criar uma lista inteira na memória. O `next()` pega apenas o primeiro resultado.

---

### 3.9 Conjuntos (`set`) e `sorted()`

```python
# Set: coleção sem repetição, sem ordem garantida
meses = {r['mes'] for r in rows if r['mes']}
# Se rows tiver '2026-05', '2026-05', '2026-06' → set = {'2026-05', '2026-06'}

# sorted(): retorna lista ordenada
meses = sorted(meses)
# ['2026-05', '2026-06']
```

---

### 3.10 f-strings (formatação de strings)

```python
nome = 'Ana'
valor = 1500.50

print(f'Nome: {nome}')                  # Nome: Ana
print(f'Valor: R$ {valor:.2f}')         # Valor: R$ 1500.50
print(f'{"título":^40}')                # centraliza em 40 chars
print(f'{"esq":<20} {"dir":>20}')       # alinhamento
```

---

### 3.11 `round()` e operações numéricas

```python
round(3.14159, 2)   # 3.14  — arredonda para 2 casas decimais

# No projeto:
saldos.append(round(acumulado, 2))

perc_orcamento = round(resumo['despesa'] / orcamento * 100, 1)
# Ex: round(850/1000 * 100, 1) = round(85.0, 1) = 85.0
```

---

### 3.12 Constantes com `_` (underscore)

Por convenção em Python, nomes que começam com `_` são **privados ao módulo**.
Não é uma regra da linguagem — é um acordo entre desenvolvedores que significa
"não use isto de fora deste arquivo".

```python
_SEM_DADOS = '<p>...</p>'   # privado — só usado dentro de graficos.py
_LAYOUT_BASE = dict(...)    # privado
_CFG = dict(...)            # privado

def grafico_pizza(...):     # público — pode ser importado de outros módulos
    ...
```

---

## 4. Flask — O Servidor Web

### 4.1 O que é Flask

Flask é um **micro-framework web** para Python. Ele recebe requisições HTTP
(GET, POST) do navegador e devolve respostas (HTML, JSON, redirecionamentos).

### 4.2 App Factory (`app.py`)

```python
def create_app():
    app = Flask(__name__)          # cria a aplicação
    app.secret_key = '...'        # necessário para sessões e flash messages
    app.register_blueprint(...)   # registra grupos de rotas
    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5001)
```

`__name__` é uma variável Python especial que contém o nome do módulo atual.
Quando você executa diretamente (`python app.py`), `__name__` vale `'__main__'`.
Por isso o `if __name__ == "__main__"` só roda o servidor quando você executa
o arquivo diretamente, não quando outro módulo o importa.

### 4.3 Blueprints

Blueprint é uma forma de **organizar rotas em grupos**. Em vez de colocar todas
as rotas em `app.py`, cada área do sistema tem seu próprio arquivo de rotas.

```python
# routes/dashboard.py
from flask import Blueprint

dashboard_bp = Blueprint('dashboard', __name__)
# 'dashboard' é o nome interno do blueprint (usado em url_for)
# __name__ ajuda o Flask a encontrar os templates e arquivos estáticos

@dashboard_bp.route('/dashboard')   # decorator que liga a URL à função
def dashboard():
    return render_template('dashboard.html', ...)
```

```python
# app.py — registra o blueprint na aplicação
app.register_blueprint(dashboard_bp)
```

### 4.4 Rotas e métodos HTTP

```python
@dashboard_bp.route('/dashboard')                   # só aceita GET (padrão)
@dashboard_bp.route('/dashboard/orcamento', methods=['POST'])  # só aceita POST
```

- **GET**: buscar uma página (acessar URL no navegador)
- **POST**: enviar dados (formulário com `method="post"`)

### 4.5 `render_template`

Lê um arquivo HTML da pasta `templates/`, substitui as variáveis Jinja2 e
devolve o HTML final para o navegador.

```python
return render_template(
    'dashboard.html',    # nome do arquivo em templates/
    resumo=resumo,       # variável 'resumo' disponível no template
    orcamento=orcamento,
    chart_pizza=grafico_pizza(gastos_por_categoria()),
)
```

### 4.6 `request` — dados da requisição

```python
from flask import request

# Dados de formulário (POST)
valor = request.form.get('orcamento', 0)
# 'orcamento' é o name="" do input no HTML
# 0 é o valor padrão se não vier nada

# Arquivo enviado (POST com enctype="multipart/form-data")
file = request.files['file']
```

### 4.7 `flash` e `redirect`

```python
from flask import flash, redirect

flash('Sucesso!', 'sucesso')   # armazena mensagem temporária na sessão
return redirect('/dashboard')  # redireciona o navegador para outra URL
```

As flash messages ficam salvas na sessão do usuário até serem lidas no template.
Após a leitura, somem automaticamente.

### 4.8 `secure_filename`

```python
from werkzeug.utils import secure_filename

secure_filename('../../../etc/passwd')  # → 'etc_passwd'
secure_filename('meu extrato.ofx')     # → 'meu_extrato.ofx'
```

Remove caracteres perigosos do nome do arquivo para evitar que um usuário mal
intencionado sobrescreva arquivos do sistema enviando um nome como `../../config.py`.

---

## 5. SQLite — O Banco de Dados

### 5.1 O que é SQLite

SQLite é um banco de dados que fica inteiro **num único arquivo** (`meu_banco.db`).
Não precisa instalar servidor. Ideal para desenvolvimento e projetos pequenos.

### 5.2 Conectar e usar

```python
import sqlite3

conexao = sqlite3.connect('meu_banco.db')   # abre (ou cria) o arquivo
conexao.row_factory = sqlite3.Row           # permite acessar colunas por nome
cursor = conexao.cursor()                   # objeto que executa os comandos SQL
```

**`row_factory = sqlite3.Row`**: sem isso, cada linha retornada é uma tupla
`(valor1, valor2, ...)` e você acessa por índice `linha[0]`. Com o `Row`,
você acessa por nome `linha['nome_coluna']` — muito mais legível.

### 5.3 Executar queries

```python
# SELECT simples
cursor.execute("SELECT * FROM categorias")
todas = cursor.fetchall()    # lista com todas as linhas
uma   = cursor.fetchone()    # só a primeira linha (ou None)

# SELECT com parâmetro (? é placeholder — NUNCA concatene strings!)
cursor.execute("SELECT * FROM categorias WHERE nome_categoria = ?", ('Moradia',))
# O segundo argumento é sempre uma TUPLA, mesmo com um único valor: ('valor',)

# INSERT
cursor.execute("INSERT INTO categorias (nome_categoria) VALUES (?)", ('Nova',))
conexao.commit()    # confirma as alterações (obrigatório para INSERT/UPDATE/DELETE)
```

**Por que usar `?` em vez de concatenar a string?**
```python
# ERRADO — vulnerável a SQL Injection
cursor.execute(f"SELECT * FROM users WHERE nome = '{nome_digitado}'")

# CORRETO — o banco trata o valor como dado, nunca como código SQL
cursor.execute("SELECT * FROM users WHERE nome = ?", (nome_digitado,))
```

### 5.4 Comandos SQL usados no projeto

```sql
-- Soma com proteção contra NULL (retorna 0 se não houver linhas)
SELECT COALESCE(SUM(valor), 0) AS total FROM transacoes WHERE tipo = 'Entrada'

-- ABS() = valor absoluto (remove o sinal negativo)
SELECT SUM(ABS(valor)) FROM transacoes WHERE tipo = 'Saída'

-- JOIN: combina dados de duas tabelas
SELECT c.nome_categoria, SUM(ABS(t.valor))
FROM transacoes t                              -- alias t para transacoes
JOIN categorias c ON t.id_categoria = c.id_categoria  -- liga pela chave
WHERE t.tipo = 'Saída'
GROUP BY c.nome_categoria                      -- agrupa por categoria
HAVING total > 0                               -- filtra grupos (como WHERE, mas pós-agrupamento)
ORDER BY total DESC                            -- ordena do maior para o menor

-- strftime: formata datas
SELECT strftime('%Y-%m', data_transacao) AS mes  -- '2026-05'
FROM transacoes
GROUP BY mes

-- INSERT OR REPLACE: insere se não existir, substitui se já existir
INSERT OR REPLACE INTO configuracoes (chave, valor) VALUES ('orcamento_mensal', '0')

-- INSERT OR IGNORE: insere se não existir, ignora silenciosamente se já existir
INSERT OR IGNORE INTO configuracoes (chave, valor) VALUES ('orcamento_mensal', '0')

-- CREATE TABLE IF NOT EXISTS: cria só se ainda não existe (seguro rodar várias vezes)
CREATE TABLE IF NOT EXISTS categorias (
    id_categoria INTEGER PRIMARY KEY AUTOINCREMENT,
    nome_categoria TEXT NOT NULL UNIQUE
)
```

### 5.5 Tipos de dados no SQLite

| Tipo SQLite | Equivalente Python | Uso no projeto |
|---|---|---|
| `INTEGER` | `int` | IDs, quantidades |
| `REAL` | `float` | Valores monetários |
| `TEXT` | `str` | Nomes, descrições, datas como string |
| `DATE` | `str` (formato ISO) | Datas armazenadas como `'2026-05-10'` |

### 5.6 FOREIGN KEY

```sql
FOREIGN KEY (id_importacao) REFERENCES importacoes(id_importacao)
```

Garante que você não pode criar uma transação apontando para uma importação que
não existe. É uma restrição de integridade entre tabelas.

---

## 6. Plotly — A Biblioteca de Gráficos

### 6.1 O que é Plotly

Plotly é uma biblioteca Python para criar gráficos interativos. Em vez de gerar
imagens (PNG, SVG), ela gera **HTML + JavaScript** que funciona no navegador —
o usuário pode dar zoom, ver tooltips ao passar o mouse, etc.

### 6.2 Como instalar

```
pip install plotly
```

### 6.3 O modelo mental do Plotly

Todo gráfico Plotly tem dois componentes:

```
go.Figure
├── data (traces)    → O QUE mostrar (os dados, o tipo de gráfico)
└── layout           → COMO mostrar (tamanho, cores, fontes, margens)
```

**Trace** = uma camada de dados. Um gráfico pode ter vários traces
(ex: duas barras — Receitas e Despesas — são dois traces).

### 6.4 `import plotly.graph_objects as go`

O módulo `graph_objects` (abreviado como `go`) contém todas as classes de gráficos.

```python
import plotly.graph_objects as go
```

### 6.5 `go.Figure`

O contêiner principal. Tudo começa aqui.

```python
# Com um único trace
fig = go.Figure(go.Pie(...))

# Com múltiplos traces (passa uma lista)
fig = go.Figure([go.Bar(...), go.Bar(...)])

# Adicionando trace depois de criar a figura
fig = go.Figure()
fig.add_trace(go.Scatter(...))
```

### 6.6 `go.Pie` — Gráfico de Pizza / Rosca

```python
go.Pie(
    labels=['Moradia', 'Supermercado', 'Transporte'],  # rótulos de cada fatia
    values=[1200.0, 250.75, 89.90],                    # tamanho de cada fatia
    hole=0.42,          # 0 = pizza sólida, 0.5 = rosca, 1 = invisível
    textinfo='percent', # o que mostrar em cada fatia: 'label', 'value', 'percent'
    hovertemplate='<b>%{label}</b><br>R$ %{value:,.2f}<extra></extra>',
    # %{label}        → substitui pelo rótulo da fatia
    # %{value:,.2f}   → valor com 2 casas decimais e separador de milhar
    # <extra></extra> → remove o texto padrão do tooltip (nome do trace)
)
```

### 6.7 `go.Bar` — Gráfico de Barras

```python
go.Bar(
    name='Receitas',             # nome na legenda
    x=['2026-04', '2026-05'],    # eixo horizontal
    y=[4500.0, 5200.0],          # altura de cada barra
    marker_color='#22c55e',      # cor das barras (hex)
    hovertemplate='R$ %{y:,.2f}<extra>Receitas</extra>',
    # %{y} → valor do eixo Y da barra
    # <extra>Texto</extra> → mostra "Texto" no canto do tooltip
)
```

**`barmode='group'`** no layout: barras lado a lado.
**`barmode='stack'`** no layout: barras empilhadas.

### 6.8 `go.Scatter` — Gráfico de Linha / Pontos

```python
go.Scatter(
    x=['2026-05-01', '2026-05-05', '2026-05-10'],  # eixo horizontal (datas)
    y=[4500.0, 3300.0, 3050.0],                    # valores
    mode='lines+markers',  # 'lines' = só linha, 'markers' = só pontos,
                           # 'lines+markers' = linha com pontos
    line=dict(color='#0055ff', width=2),    # cor e espessura da linha
    marker=dict(size=5, color='#0055ff'),   # tamanho e cor dos pontos
    fill='tozeroy',         # preenche a área entre a linha e o zero
    fillcolor='rgba(0, 85, 255, 0.07)',  # cor do preenchimento (com transparência)
    hovertemplate='%{x}<br><b>R$ %{y:,.2f}</b><extra>Saldo</extra>',
)
```

**Formatos de cor aceitos pelo Plotly:**
- `'#0055ff'` — hexadecimal
- `'rgba(0, 85, 255, 0.07)'` — RGB com alpha (transparência de 0 a 1)
- `'blue'`, `'red'`, `'green'` — nomes em inglês

### 6.9 `go.Indicator` — Gauge (Medidor)

O gauge é um medidor tipo velocímetro. É o tipo de trace mais complexo.

```python
go.Indicator(
    mode='gauge+number+delta',
    # 'gauge'  → mostra o velocímetro
    # 'number' → mostra o número atual no centro
    # 'delta'  → mostra a diferença em relação a uma referência

    value=850.0,      # valor atual (posição do ponteiro)

    number=dict(
        prefix='R$ ',        # texto antes do número
        valueformat=',.2f',  # formato: vírgula como separador de milhar, 2 decimais
    ),

    delta=dict(
        reference=1000.0,             # valor de referência para calcular a diferença
        increasing=dict(color='#ef4444'),  # cor quando o valor subiu (ruim = vermelho)
        decreasing=dict(color='#22c55e'),  # cor quando o valor caiu (bom = verde)
        valueformat=',.2f',
    ),

    gauge=dict(
        axis=dict(
            range=[0, 1200],      # mínimo e máximo da escala
            tickprefix='R$ ',     # prefixo nos marcadores da escala
            nticks=5,             # quantidade de marcadores na escala
        ),
        bar=dict(color='#0055ff'),   # cor do ponteiro/barra de progresso

        bgcolor='#f9f9f9',   # cor de fundo do gauge
        borderwidth=0,        # largura da borda (0 = sem borda)

        steps=[              # faixas coloridas de fundo (zonas)
            dict(range=[0, 800],    color='#dcfce7'),  # verde claro (0-80%)
            dict(range=[800, 1000], color='#fef9c3'),  # amarelo claro (80-100%)
            dict(range=[1000, 1200], color='#fee2e2'), # vermelho claro (acima)
        ],

        threshold=dict(             # linha vertical marcando o limite
            line=dict(color='#000', width=3),
            thickness=0.75,         # altura da linha (0 a 1, relativo ao gauge)
            value=1000.0,           # posição da linha (o orçamento)
        ),
    ),
)
```

### 6.10 `fig.update_layout` — Configurações visuais

```python
fig.update_layout(
    height=310,                           # altura em pixels
    paper_bgcolor='rgba(0,0,0,0)',        # fundo externo ao gráfico (transparente)
    plot_bgcolor='rgba(0,0,0,0)',         # fundo interno do gráfico (transparente)
    font=dict(
        family='Arial, Helvetica, sans-serif',
        size=12,
        color='#444',
    ),
    margin=dict(t=10, b=40, l=60, r=20),
    # t = top (cima), b = bottom (baixo), l = left (esquerda), r = right (direita)
    # Em pixels. Controla o espaço entre o gráfico e a borda do container.

    showlegend=True,
    legend=dict(
        orientation='h',    # 'h' = horizontal, 'v' = vertical
        y=-0.25,            # posição Y (negativo = abaixo do gráfico)
        x=1.02,             # posição X (>1 = fora do gráfico à direita)
    ),

    barmode='group',        # só para gráficos de barra: 'group' ou 'stack'

    xaxis=dict(
        showgrid=False,     # remove as linhas de grade verticais
    ),
    yaxis=dict(
        tickprefix='R$ ',   # prefixo nos números do eixo Y
        gridcolor='#f0f0f0', # cor das linhas de grade
        zeroline=True,       # mostra linha no zero
        zerolinecolor='#ddd',
    ),
)
```

### 6.11 `fig.to_html` — Exportar para HTML

```python
html_string = fig.to_html(
    full_html=False,       # False = só o <div> + <script>, sem <html><head><body>
    include_plotlyjs=False, # False = não inclui o JS do Plotly (já está no CDN)
    config=_CFG,           # passa configurações de comportamento (zoom, barra, etc.)
)
```

**`config`** controla o comportamento interativo:
```python
_CFG = dict(
    responsive=True,       # o gráfico redimensiona com a janela
    displayModeBar=False,  # esconde a barra de ferramentas do Plotly (câmera, zoom, etc.)
)
```

### 6.12 `hovertemplate` — Formato do Tooltip

Quando o usuário passa o mouse sobre um dado, o Plotly mostra um tooltip.
O `hovertemplate` controla o que aparece.

```python
hovertemplate='<b>%{label}</b><br>R$ %{value:,.2f}<br>%{percent}<extra></extra>'
```

| Placeholder | O que substitui |
|---|---|
| `%{label}` | Rótulo da fatia (pizza) |
| `%{value}` | Valor numérico |
| `%{value:,.2f}` | Valor com formato: `,` = separador de milhar, `.2f` = 2 decimais |
| `%{x}` | Valor do eixo X |
| `%{y}` | Valor do eixo Y |
| `%{percent}` | Percentual (pizza) |
| `<b>texto</b>` | HTML — negrito |
| `<br>` | HTML — quebra de linha |
| `<extra></extra>` | Remove o nome do trace do tooltip |

---

## 7. Jinja2 — Os Templates HTML

Jinja2 é o motor de templates do Flask. Permite misturar Python com HTML.

### 7.1 Variáveis

```html
<!-- Flask passou: resumo={'receita': 4500.0, ...} -->
{{ resumo.receita }}
{{ resumo['receita'] }}   <!-- mesma coisa -->

<!-- Formatação com filtro -->
{{ "%.2f"|format(resumo.receita) }}   <!-- 4500.00 -->
```

### 7.2 Condicionais

```html
{% if resumo.saldo >= 0 %}
    <span class="verde">Positivo</span>
{% else %}
    <span class="vermelho">Negativo</span>
{% endif %}
```

### 7.3 Loops

```html
{% for category, message in messages %}
    <div class="alerta {{ category }}">{{ message }}</div>
{% endfor %}
```

### 7.4 Filtro `| safe`

Por padrão, o Jinja2 **escapa** todo HTML (transforma `<` em `&lt;`).
O filtro `| safe` diz "confio neste conteúdo, não escape".

```html
<!-- chart_pizza contém uma string HTML gerada pelo Plotly -->
{{ chart_pizza | safe }}
<!-- Sem | safe apareceria o texto literal do HTML em vez do gráfico -->
```

Use `| safe` **apenas** com conteúdo gerado pelo seu próprio código Python,
nunca com dados vindos diretamente do usuário.

### 7.5 Flash Messages

```html
{% with messages = get_flashed_messages(with_categories=true) %}
    {% if messages %}
        {% for category, message in messages %}
            <!-- category = 'sucesso' ou 'erro' (vira classe CSS) -->
            <div class="alerta {{ category }}">{{ message }}</div>
        {% endfor %}
    {% endif %}
{% endwith %}
```

---

## 8. Arquivo por Arquivo

### `app.py`
Ponto de entrada. Cria e configura o Flask usando o padrão **Application Factory**
(`create_app()`). Registra os blueprints e inicializa banco + categorias ao subir.

### `config.py`
Centraliza todas as configurações em uma classe. Facilita mudar valores sem
procurar em vários arquivos.

### `routes/importacao.py`
Contém as duas rotas originais: `GET /` (tela inicial) e `POST /upload`
(processa o arquivo OFX). Orquestra todo o fluxo de importação.

### `routes/dashboard.py`
Rota `GET /dashboard`: busca dados, gera gráficos, renderiza template.
Rota `POST /dashboard/orcamento`: salva o orçamento enviado pelo formulário.

### `services/database.py`
Única responsabilidade: lidar com a conexão ao banco. Cria as tabelas e
fornece `conectar_banco()` para todos os outros serviços.

### `services/leitor_ofx.py`
Usa `ofxparse` para transformar o arquivo binário OFX em objetos Python
com atributos como `.amount`, `.date`, `.memo`.

### `services/categorizador.py`
Dicionário de palavras-chave por categoria. A função `categorizar_transacao()`
percorre esse dicionário e retorna a primeira categoria cujas palavras aparecem
na descrição da transação.

### `services/salvar_transacoes.py`
Coordenador: recebe os dados já processados e chama os models para persistir
no banco. Cuida de abrir/fechar conexão e tratar erros de INSERT.

### `services/dados_dashboard.py`
Todas as queries SQL que alimentam a dashboard. Cada função retorna dados
em formato Python puro (dicts e listas) — sem saber nada sobre gráficos.

### `services/graficos.py`
Recebe dados Python e devolve HTML. É a camada de visualização em Python.
Cada função cria uma `go.Figure`, configura o layout e retorna o HTML via
`fig.to_html()`.

### `models/categoria.py`, `models/importacao.py`, `models/transacao.py`
Cada model corresponde a uma tabela. Contêm apenas os métodos de SQL
(INSERT, SELECT) daquela entidade específica — padrão **Active Record simplificado**.

---

## 9. Sugestões de Como Continuar Aprendendo

### Plotly

| Recurso | O que tem |
|---|---|
| `plotly.com/python` | Documentação oficial com exemplos interativos |
| `plotly.com/python/bar-charts` | Todos os parâmetros de barras |
| `plotly.com/python/pie-charts` | Todos os parâmetros de pizza |
| `plotly.com/python/indicator` | Gauge e outros indicadores |
| `plotly.com/python/reference` | Referência completa de todos os parâmetros |

**Experimento prático:** abra um terminal Python e rode:
```python
import plotly.graph_objects as go
fig = go.Figure(go.Bar(x=['Jan', 'Fev', 'Mar'], y=[100, 200, 150]))
fig.show()   # abre no navegador automaticamente
```

### Flask

| Recurso | O que tem |
|---|---|
| `flask.palletsprojects.com/quickstart` | Tutorial oficial passo a passo |
| `flask.palletsprojects.com/blueprints` | Como organizar rotas em blueprints |

### SQL / SQLite

| Recurso | O que tem |
|---|---|
| `sqlitetutorial.net` | Tutorial completo de SQLite com exemplos |
| `sqlzoo.net` | Exercícios interativos de SQL |
| `sqlite.org/lang.html` | Referência completa da linguagem SQL no SQLite |

### Python geral

| Recurso | O que tem |
|---|---|
| `docs.python.org/3/tutorial` | Tutorial oficial do Python |
| `real python` (realpython.com) | Artigos didáticos sobre cada conceito |
| Livro: *Python Fluente* (Luciano Ramalho) | O mais completo sobre Python intermediário/avançado |

### Como praticar com este projeto

1. **Adicione um novo gráfico**: crie uma função em `graficos.py` que mostre
   as 5 maiores despesas individuais (não por categoria).

2. **Filtre por mês**: modifique `dados_dashboard.py` para aceitar um parâmetro
   de mês e retornar apenas as transações daquele mês.

3. **Adicione uma tabela**: além dos gráficos, mostre uma tabela HTML com as
   últimas 10 transações na dashboard.

4. **Teste `fig.show()`**: em vez de `fig.to_html()`, use `fig.show()` num
   script separado para ver qualquer gráfico no navegador durante o desenvolvimento.
