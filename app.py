import os
import oracledb
from flask import Flask, request, render_template_string, redirect, url_for

app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt-PT">
<head>
    <meta charset="UTF-8">
    <title>As Crónicas de Kepler-186f</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background-color: #1e1e2f; color: #f4f4f9; }
        h1, h2 { color: #00d2ff; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 30px; background-color: #2a2a40; }
        th, td { border: 1px solid #444; padding: 12px; text-align: left; }
        th { background-color: #005c8a; color: white; }
        .form-container { background: #2a2a40; padding: 20px; border-radius: 8px; border: 1px solid #444; }
        select, button { padding: 10px; margin-top: 10px; font-size: 16px; width: 100%; box-sizing: border-box; }
        select { background-color: #1e1e2f; color: white; border: 1px solid #555; }
        button { background-color: #00d2ff; color: #000; border: none; cursor: pointer; font-weight: bold; margin-top: 20px;}
        button:hover { background-color: #00a8cc; }
        .mensagem { padding: 15px; margin-bottom: 20px; border-radius: 5px; background-color: #27ae60; color: white; font-weight: bold; }
        .erro { background-color: #e74c3c; }
    </style>
</head>
<body>
    <h1>Painel do Governador da Colónia - Kepler-186f</h1>
    
    {% if mensagem %}
    <div class="mensagem {% if 'Erro' in mensagem %}erro{% endif %}">
        {{ mensagem }}
    </div>
    {% endif %}

    <h2>Mercado Intergaláctico (Ativos Atuais)</h2>
    <table>
        <tr>
            <th>ID</th>
            <th>Nome</th>
            <th>Setor</th>
            <th>Preço Base (Créditos)</th>
            <th>Estoque</th>
        </tr>
        {% for ativo in ativos %}
        <tr>
            <td>{{ ativo[0] }}</td>
            <td>{{ ativo[1] }}</td>
            <td>{{ ativo[2] }}</td>
            <td>{{ ativo[3] }}</td>
            <td>{{ ativo[4] }}</td>
        </tr>
        {% else %}
        <tr><td colspan="5">A aguardar ligação aos servidores de comunicação da Terra... (Nenhum ativo encontrado).</td></tr>
        {% endfor %}
    </table>

    <div class="form-container">
        <h2>Aplicar Evento de Flutuação</h2>
        <form action="/processar" method="POST">
            <label for="setor">Selecione o Setor Afetado:</label>
            <select name="setor" id="setor" required>
                <option value="MINERAL">MINERAL</option>
                <option value="COMBUSTIVEL">COMBUSTÍVEL</option>
                <option value="DADOS">DADOS</option>
            </select>
            
            <br><br>
            
            <label for="evento">Selecione o Evento Detetado:</label>
            <select name="evento" id="evento" required>
                <option value="RADIACAO">Tempestade de Radiação Gama (Queda de 20% no preço)</option>
                <option value="DESCOBERTA_MINA">Descoberta de Nova Mina (Aumento de 50% no preço)</option>
            </select>

            <button type="submit">Executar Protocolo de Flutuação</button>
        </form>
    </div>
</body>
</html>
"""

def obter_conexao():
    
    return oracledb.connect(
        user="rm566058",
        password="221106",
        dsn="oracle.fiap.com.br:1521/orcl"
    )

@app.route('/')
def index():
    mensagem = request.args.get('mensagem')
    ativos = []
    try:
        conexao = obter_conexao()
        cursor = conexao.cursor()
        cursor.execute("SELECT id_ativo, nome, setor, preco_base, estoque FROM TB_ATIVOS_GALACTICOS ORDER BY id_ativo")
        ativos = cursor.fetchall()
        conexao.close()
    except Exception as e:
        mensagem = f"Erro na ligação à base de dados Oracle: {str(e)}"
        
    return render_template_string(HTML_TEMPLATE, ativos=ativos, mensagem=mensagem)

@app.route('/processar', methods=['POST'])
def processar_evento():
    setor_recebido = request.form.get('setor')
    evento_recebido = request.form.get('evento')

    try:
        conexao = obter_conexao()
        cursor = conexao.cursor()

    
        plsql_block = """
        DECLARE
            -- Declarando as variáveis
            v_setor      TB_ATIVOS_GALACTICOS.setor%TYPE := :setor;
            v_evento     VARCHAR2(50) := :evento;
            v_fator      NUMBER;
            v_novo_preco TB_ATIVOS_GALACTICOS.preco_base%TYPE;
            
            -- Cursor para buscar os ativos
            CURSOR c_ativos IS
                SELECT id_ativo, preco_base 
                FROM TB_ATIVOS_GALACTICOS 
                WHERE setor = v_setor;
        BEGIN
            -- If e else para fazer a aplicação do ajuste de acordo com o evento
            IF v_evento = 'RADIACAO' THEN
                v_fator := 0.8; -- Queda de 20%
            ELSIF v_evento = 'DESCOBERTA_MINA' THEN
                v_fator := 1.5; -- Aumento de 50%
            ELSE
                v_fator := 1.0; -- Mantém o preço original por segurança
            END IF;
            
            -- Percorre os ativos do banco e aplica as alterações
            FOR r_ativo IN c_ativos LOOP
                v_novo_preco := r_ativo.preco_base * v_fator;
                
                UPDATE TB_ATIVOS_GALACTICOS
                SET preco_base = v_novo_preco
                WHERE id_ativo = r_ativo.id_ativo;
            END LOOP;
            
            COMMIT;
        END;
        """
        
        cursor.execute(plsql_block, setor=setor_recebido, evento=evento_recebido)
        conexao.close()
        
        return redirect(url_for('index', mensagem=f"Sucesso! Evento de {evento_recebido} aplicado no setor {setor_recebido}."))

    except Exception as e:
        return redirect(url_for('index', mensagem=f"Erro ao executar o protocolo: {str(e)}"))

if __name__ == '__main__':
    app.run(debug=True)