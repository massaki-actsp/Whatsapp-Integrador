import csv, io, re, secrets, time
import armazenamento as storage
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import request, abort
from armazenamento import db, read, seal, ident, now

ZONE = ZoneInfo("America/Sao_Paulo")
OPCOES = ["Confirmar", "Não poderei comparecer"]
RESPOSTAS = ["Confirmada", "Não comparecerá", "Aguardando"]


def registrar_evento(q, row, evento, novo, *, eid=None, recibo="-", dados=None):
    q(
        """INSERT INTO agenda_eventos(id,consulta,momento,evento,anterior,novo,corpo,recibo)
           VALUES(?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING""",
        (eid or secrets.token_hex(24), row["id"], time.time_ns()//1_000_000,
         evento, row["resposta"], novo, seal(dados or {}), recibo),
    )


def historico(q, consulta):
    return [
        dict(momento=r["momento"], evento=r["evento"], anterior=r["anterior"],
             novo=r["novo"], recibo=r["recibo"], motivo=read(r).get("motivo", ""),
             tentativa=read(r).get("tentativa",""))
        for r in q("""SELECT * FROM agenda_eventos WHERE consulta=?
                       ORDER BY momento DESC,id DESC LIMIT 100""", (consulta,))
    ]


def proximo_recibo(q):
    r = q("""UPDATE agenda_eventos SET recibo='Enviando',reclamado=? WHERE id=(
        SELECT e.id FROM agenda_eventos e JOIN consultas c ON c.id=e.consulta
        WHERE e.recibo='Pendente' AND e.momento>=? AND c.horario>? AND c.envio='Enviado'
        AND c.resposta=e.novo ORDER BY e.momento,e.id LIMIT 1)
        AND recibo='Pendente' RETURNING *""", (now(),(now()-3600)*1000,now())).fetchone()
    if not r:
        return None
    item=read(r)
    consulta=q("SELECT * FROM consultas WHERE id=?", (r["consulta"],)).fetchone()
    if r["evento"]=="Descarte de enquete":
        if not consulta or consulta["mensagem"]!=item.get("hash_enquete"):
            q("UPDATE agenda_eventos SET recibo='Cancelado' WHERE id=?", (r["id"],))
            return None
        cadastro=read(consulta)
        if (not item.get("alvo") or cadastro.get("alvo_descarte")!=item["alvo"]
                or item["alvo"].get("chat") not in cadastro.get("ids",[])):
            q("UPDATE agenda_eventos SET recibo='Cancelado' WHERE id=?", (r["id"],))
            return None
        return dict(id="descarte:"+r["id"],acao="descartar", alvo=item["alvo"],aliases=cadastro.get("ids",[]))
    texto=("Sua presença foi confirmada e registrada definitivamente."
           if r["novo"] == RESPOSTAS[0] else "Sua ausência foi registrada definitivamente.")
    if item.get("descartavel"):
        cadastro=read(consulta)
        titulo="✅ *PRESENÇA CONFIRMADA*" if r["novo"]==RESPOSTAS[0] else "❌ *AUSÊNCIA REGISTRADA*"
        texto=(f"{titulo}\n\nNome: {cadastro['nome']}\nData: {cadastro['data']}\nHorário: {cadastro['hora']}\n\n"
               "Sua resposta foi registrada definitivamente.")
    return dict(id="recibo:"+r["id"], telefone=item["autor"],
                texto=texto+" Para alterar sua resposta, entre em contato com a equipe de atendimento.")


def agendar_descarte(q, consulta, r):
    """Uma solicitação por primeira resposta, após aceite do comprovante."""
    item=read(r)
    if (r["recibo"]!="Enviado" or not item.get("descartavel")
            or consulta["mensagem"]!=item.get("hash_enquete")
            or consulta["resposta"]!=r["novo"] or consulta["envio"]!="Enviado"
            or consulta["horario"]<=now()):
        return
    if item.get("descarte_ao_alterar") and not q(
        "SELECT 1 FROM agenda_eventos WHERE id=?", (ident("gatilho:"+r["id"]),)
    ).fetchone():
        return
    alvo=item.get("alvo")
    registrar_evento(q,consulta,"Descarte de enquete",r["novo"],
        eid=ident("descarte:"+r["id"]),
        recibo="Pendente" if alvo else "Indisponível",
        dados={"alvo":alvo,"hash_enquete":item["hash_enquete"]})


def acionar_descarte_por_alteracao(q, row, item):
    if not item.get("descarte_ao_alterar") or row["resposta"]=="Aguardando":
        return False
    # A consulta já está bloqueada na transação do voto. Ache apenas o
    # comprovante deste ciclo; uma reabertura cria outra mensagem.
    for r in q("""SELECT * FROM agenda_eventos WHERE consulta=?
                 AND evento='Primeira resposta' AND novo=?""",
               (row["id"],row["resposta"])).fetchall():
        if read(r).get("hash_enquete")!=row["mensagem"]:
            continue
        chave=ident("gatilho:"+r["id"])
        if q("SELECT 1 FROM agenda_eventos WHERE id=?", (chave,)).fetchone():
            return False
        registrar_evento(q,row,"Descarte por alteração acionado",row["resposta"],
                         eid=chave,dados={"hash_enquete":row["mensagem"]})
        agendar_descarte(q,row,r)
        return True
    return False


def resultado_recibo(q,d):
    estado={"Enviada":"Enviado","Sem confirmação":"Verificar envio"}.get(d["estado"],d["estado"])
    # Ordem dos bloqueios igual à do voto/reabertura no PostgreSQL:
    # primeiro consulta, depois evento. Evita perder o gatilho concorrente.
    eid=d["id"].split(":",1)[1]
    evento=q("SELECT consulta FROM agenda_eventos WHERE id=? AND evento='Primeira resposta'",(eid,)).fetchone()
    if not evento:
        return
    consulta=q("SELECT * FROM consultas WHERE id=?"+(" FOR UPDATE" if storage.PG else ""),
               (evento["consulta"],)).fetchone()
    if not consulta:
        return
    r=q("""UPDATE agenda_eventos SET recibo=? WHERE id=? AND recibo='Enviando'
           AND evento='Primeira resposta' RETURNING *""",
        (estado,eid)).fetchone()
    if not r or estado!="Enviado":
        return
    agendar_descarte(q,consulta,r)


def resultado_descarte(q,d):
    if d.get("estado") not in ("Solicitada","Indisponível","Verificar exclusão"):
        abort(400)
    causas=("alvo_invalido","modulo_colecoes","busca_mensagem","mensagem_nao_encontrada",
            "tipo_incompativel","autoria_invalida","identidade_divergente","id_serial_divergente",
            "id_mensagem_divergente","id_conversa_divergente","modulo_capacidade","identidade_conversa",
            "formato_conversa_nao_reconhecido","alias_conversa_nao_autorizado","alias_conversa_sem_vinculo",
            "consulta_capacidade","revogacao_nao_permitida","busca_conversa","conversa_nao_encontrada",
            "conversa_divergente","modulo_comando","versao_web","comando_aceito","comando_incerto",
            "resultado_invalido","contexto_navegador")
    motivo=d.get("motivo_descarte")
    if motivo is not None and motivo not in causas:
        abort(400)
    eid=d["id"].split(":",1)[1]
    r=q("""SELECT * FROM agenda_eventos WHERE id=? AND recibo='Enviando'
           AND evento='Descarte de enquete'""",(eid,)).fetchone()
    if not r:
        return
    item=read(r)
    if motivo:
        item["motivo"]=motivo
    q("""UPDATE agenda_eventos SET recibo=?,corpo=? WHERE id=? AND recibo='Enviando'
          AND evento='Descarte de enquete'""",(d["estado"],seal(item),eid))


def alvo_diagnostico_descarte(q):
    """Sondagem somente leitura da última falha elegível, sem retirar da fila."""
    rows=q("""SELECT e.*,c.mensagem AS mensagem_atual,c.corpo AS consulta_corpo
              FROM agenda_eventos e JOIN consultas c ON c.id=e.consulta
              WHERE e.evento='Descarte de enquete' AND e.recibo='Indisponível'
                AND c.envio='Enviado' AND c.resposta=e.novo AND c.horario>?
              ORDER BY e.momento DESC,e.id DESC""",(now(),)).fetchall()
    for r in rows:
        item=read(r)
        cadastro=read({"corpo":r["consulta_corpo"]})
        alvo=item.get("alvo")
        if (alvo and item.get("hash_enquete")==r["mensagem_atual"]
                and cadastro.get("alvo_descarte")==alvo and cadastro.get("descartavel")
                and alvo.get("chat") in cadastro.get("ids",[])
                and ident("poll:"+str(alvo.get("id")))==r["mensagem_atual"]):
            return {"alvo":alvo,"aliases":cadastro.get("ids",[])}
    return {"alvo":None}


def importar(texto, modo):
    if modo not in ["links", "enquete", "enquete_descartavel", "enquete_ao_alterar"] or not isinstance(texto, str):
        raise ValueError("Selecione o modo de envio e um CSV.")
    descarte_ao_alterar=modo=="enquete_ao_alterar"
    descartavel=modo in ("enquete_descartavel","enquete_ao_alterar")
    if descartavel:
        modo="enquete"
    linhas = texto.strip().lstrip("\ufeff").splitlines()
    if not linhas:
        raise ValueError("Arquivo vazio.")
    sep = ";" if ";" in linhas[0] else ","
    reader = csv.DictReader(io.StringIO("\n".join(linhas)), delimiter=sep, strict=True)
    reader.fieldnames = [v.strip().lower() for v in reader.fieldnames]
    if sorted(reader.fieldnames) != ["data", "hora", "nome", "telefone"]:
        raise ValueError("Use as colunas nome;telefone;data;hora.")
    itens = []
    vistos = set()
    for r in reader:
        erro = f"Linha {reader.line_num}: "
        if None in r or None in r.values():
            raise ValueError(erro + "confira as quatro colunas.")
        tel = re.sub(r"[ ()+-]", "", r["telefone"])
        if not re.fullmatch("[1-9][0-9]{7,14}", tel) or (
            tel.startswith("55") and len(tel) not in (12, 13)
        ):
            raise ValueError(erro + "telefone inválido. Inclua DDI e DDD.")
        nome = " ".join(r["nome"].split())
        if not 0 < len(nome) <= 70 or nome[0] in "=+-@":
            raise ValueError(erro + "confira o nome.")
        try:
            dt = datetime.strptime(
                r["data"].strip() + " " + r["hora"].strip(), "%d/%m/%Y %H:%M"
            ).replace(tzinfo=ZONE)
        except ValueError:
            raise ValueError(erro + "use DD/MM/AAAA e HH:MM.")
        ts = int(dt.timestamp())
        if ts <= now() or ts > now() + 366 * 86400:
            raise ValueError(erro + "a consulta precisa ocorrer nos próximos 366 dias.")
        k = ident(f"agenda:{tel}:{ts}")
        if k in vistos:
            raise ValueError(erro + "telefone e horário duplicados.")
        vistos.add(k)
        pergunta = dt.strftime(
            "Você poderá comparecer à consulta de %d/%m/%Y às %H:%M (horário de Brasília)?"
        )
        itens.append(
            dict(
                nome=nome,
                telefone=tel,
                data=dt.strftime("%d/%m/%Y"),
                hora=dt.strftime("%H:%M"),
                horario=ts,
                modo=modo,
                descartavel=descartavel,
                descarte_ao_alterar=descarte_ao_alterar,
                pergunta=pergunta,
                chave=k,
            )
        )
    if not 1 <= len(itens) <= 200:
        raise ValueError("Inclua entre 1 e 200 consultas por lote.")
    return itens


def registrar(app, audit):
    @app.post("/ui/importar")
    def importar_csv():
        d = request.get_json()
        try:
            itens = importar(d.get("csv"), d.get("modo"))
        except (ValueError, csv.Error) as e:
            return str(e), 400
        if not d.get("enviar"):
            return dict(itens=itens)
        if d.get("autorizado") is not True:
            abort(400)
        audit("envio_consultas")
        total = 0
        with db() as q:
            for item in itens:
                total += q(
                    """INSERT INTO consultas(id,chave,corpo,horario,envio,criado,resposta)
                            VALUES(?,?,?,?,?,?,?) ON CONFLICT DO NOTHING""",
                    (
                        secrets.token_hex(12),
                        item["chave"],
                        seal(item),
                        item["horario"],
                        "Na fila",
                        now(),
                        "Aguardando",
                    ),
                ).rowcount
        return dict(total=total, ignoradas=len(itens) - total)

    @app.get("/ui/consultas")
    def listar_consultas():
        with db() as q:
            return dict(
                itens=[
                    exibir(row)
                    for row in q("SELECT * FROM consultas ORDER BY horario,id")
                ]
            )

    @app.post("/ui/suspender")
    def suspender():
        audit("suspender_lembrete")
        with db() as q:
            q(
                "UPDATE consultas SET envio='Suspenso' WHERE id=? AND envio='Na fila'",
                (request.get_json()["id"],),
            )
        return "", 204

    @app.post("/ui/renovar")
    def renovar():
        d = request.get_json()
        if not isinstance(d, dict) or d.get("autorizado") is not True:
            abort(400)
        audit("renovar_lembrete")
        with db() as q:
            n = q(
                """UPDATE consultas SET envio='Na fila',criado=?,reclamado=NULL
                   WHERE id=? AND envio='Expirado' AND reclamado IS NULL AND horario>?""",
                (now(), d.get("id"), now()),
            ).rowcount
            if not n:
                return "Somente lembretes expirados, futuros e nunca retirados da fila podem ser renovados.", 409
        return "", 204

    @app.post("/ui/tentar-novamente")
    def tentar_novamente():
        d=request.get_json()
        if not isinstance(d,dict) or d.get("autorizado") is not True or not isinstance(d.get("id"),str):
            abort(400)
        with db() as q:
            row=q("SELECT * FROM consultas WHERE id=?"+(" FOR UPDATE" if storage.PG else ""),(d["id"],)).fetchone()
            if not row or row["envio"]!="Falhou" or row["mensagem"] or row["resposta"]!="Aguardando" or row["horario"]<=now():
                return "Somente falhas anteriores ao envio, de consultas futuras e sem resposta, podem ser tentadas novamente.",409
            item=read(row)
            if item.get("falha_etapa")=="envio":
                return "Envio incerto. Confira manualmente; não será reenviado.",409
            for k in ("ids","alvo_descarte","falha_etapa","falha_causa"):
                item.pop(k,None)
            item["ciclo_enquete"]=secrets.token_hex(16)
            n=q("""UPDATE consultas SET envio='Na fila',criado=?,reclamado=NULL,corpo=?
                WHERE id=? AND envio='Falhou' AND mensagem IS NULL AND resposta='Aguardando'""",
                (now(),seal(item),row["id"])).rowcount
            if not n:
                abort(409)
            registrar_evento(q,row,"Nova tentativa autorizada","Aguardando")
        return "",204

    @app.post("/ui/historico-consulta")
    def historico_consulta():
        d=request.get_json()
        if not isinstance(d,dict) or not isinstance(d.get("id"),str):
            abort(400)
        with db() as q:
            return dict(eventos=historico(q,d["id"]))

    @app.post("/ui/reabrir-consulta")
    def reabrir_consulta():
        d=request.get_json()
        if not isinstance(d,dict) or d.get("autorizado") is not True or not isinstance(d.get("id"),str):
            abort(400)
        motivo=d.get("motivo")
        if not isinstance(motivo,str) or not 1<=len(motivo.strip())<=120:
            return "Informe um motivo de 1 a 120 caracteres, sem dados sensíveis.",400
        with db() as q:
            row=q("SELECT * FROM consultas WHERE id=?"+(" FOR UPDATE" if storage.PG else ""), (d["id"],)).fetchone()
            if not row or read(row)["modo"]!="enquete" or row["envio"]!="Enviado" or row["horario"]<=now() or row["resposta"]=="Aguardando":
                return "Somente enquetes respondidas de consultas futuras podem ser reabertas.",409
            # Cancela recibo ainda pendente, mas não permite reabrir enquanto outro estiver em envio.
            q("UPDATE agenda_eventos SET recibo='Cancelado' WHERE consulta=? AND recibo='Pendente'",(row["id"],))
            if q("SELECT 1 FROM agenda_eventos WHERE consulta=? AND recibo='Enviando'",(row["id"],)).fetchone():
                abort(409,"Aguarde o resultado do recibo em envio.")
            item=read(row)
            item.pop("ids",None)
            item.pop("alvo_descarte",None)
            item["ciclo_enquete"]=secrets.token_hex(16)
            n=q("""UPDATE consultas SET resposta='Aguardando', atualizado=0, envio='Na fila', criado=?,
                        reclamado=NULL,mensagem=NULL,corpo=? WHERE id=? AND resposta=? AND atualizado=?""",
                (now(),seal(item),row["id"],row["resposta"],row["atualizado"])).rowcount
            if not n:
                abort(409)
            registrar_evento(q,row,"Reabertura por admin","Aguardando",dados={"motivo":motivo.strip()})
        return "",204

    @app.post("/ponte/retorno")
    def retorno():
        d = request.get_json()
        opcao = d.get("opcao")
        if type(opcao) != int or opcao not in [0, 1, 2]:
            abort(400)
        stamp = d.get("quando")
        if not isinstance(stamp, int) or stamp > (now() + 60) * 1000:
            abort(400)
        poll = bool(d.get("enquete"))
        with db() as q:
            if poll:
                row = q(
                    "SELECT * FROM consultas WHERE mensagem=?" + (" FOR UPDATE" if storage.PG else ""),
                    (ident("poll:" + d["enquete"]),),
                ).fetchone()
            elif "nome_confirmacao" in d:
                # Sem código na mensagem: só confirmar se a associação for inequívoca.
                nome = d.get("nome_confirmacao")
                autor = d.get("autor")
                if opcao != 0 or not isinstance(nome, str) or not 0 < len(nome) <= 70:
                    abort(400)
                if not isinstance(autor, str) or not re.fullmatch(r"[0-9]+@(lid|c[.]us)", autor):
                    abort(400)
                candidatos = []
                aguardando = False
                for registro in q(
                    "SELECT * FROM consultas WHERE envio IN ('Enviado','Enviando','Verificar envio')"
                ).fetchall():
                    obj = read(registro)
                    if obj["modo"] != "links" or obj["nome"].casefold() != nome.casefold():
                        continue
                    ids = set(obj.get("ids", [])) | {obj["telefone"] + "@c.us"}
                    if registro["envio"] == "Enviando" and (autor in ids or autor.endswith("@lid")):
                        aguardando = True
                    if autor in ids:
                        candidatos.append(registro)
                    elif registro["envio"] == "Verificar envio" and autor.endswith("@lid") and not obj.get("ids"):
                        # Sem aliases conhecidos, não é seguro descartar este envio incerto.
                        return dict(aceita=False, motivo="ambiguo")
                if aguardando:
                    return dict(repetir=True)
                if len(candidatos) != 1:
                    return dict(aceita=False, motivo="ambiguo" if candidatos else "sem_vinculo")
                row = candidatos[0]
                if not read(row).get("confirmacao_nome"):
                    return dict(aceita=False, motivo="sem_vinculo")
            else:
                row = q(
                    "SELECT * FROM consultas WHERE id=?", (d.get("codigo"),)
                ).fetchone()
            if not row or row["envio"] == "Enviando":
                return dict(repetir=True)
            if (
                row["envio"] != "Enviado"
                or row["horario"] <= now()
                or stamp < row["criado"] * 1000 - 60000
            ):
                return dict(aceita=False)
            item = read(row)
            if (item["modo"] == "enquete") != poll or (not poll and opcao == 2):
                return dict(aceita=False)
            if d.get("autor") not in item["ids"]:
                return dict(aceita=False)
            if poll:
                # Eventos repetidos têm a mesma chave; alterações e remoções nunca substituem a primeira escolha.
                eid=ident(f"voto:{row['mensagem']}:{stamp}:{opcao}:{d['autor']}")
                if q("SELECT 1 FROM agenda_eventos WHERE id=?", (eid,)).fetchone():
                    return dict(aceita=True, motivo="duplicado")
                if opcao == 2 or row["resposta"] != "Aguardando":
                    registrar_evento(q,row,"Remoção ignorada" if opcao==2 else "Voto posterior ignorado",
                        row["resposta"],eid=eid,dados={"tentativa":RESPOSTAS[opcao]})
                    # Não confundir remoção anterior à primeira resposta,
                    # reentrega do mesmo voto ou evento cronologicamente antigo.
                    gatilho=False
                    if (row["resposta"]!="Aguardando" and stamp>=row["atualizado"]
                            and RESPOSTAS[opcao]!=row["resposta"]):
                        gatilho=acionar_descarte_por_alteracao(q,row,item)
                    return dict(aceita=True,motivo="bloqueado",gatilho_descarte=gatilho)
                n=q("""UPDATE consultas SET resposta=?,atualizado=? WHERE id=?
                       AND resposta='Aguardando' AND atualizado<? AND mensagem=?""",
                    (RESPOSTAS[opcao],stamp,row["id"],stamp,row["mensagem"])).rowcount
                if not n:
                    return dict(aceita=True,motivo="bloqueado")
                registrar_evento(q,row,"Primeira resposta",RESPOSTAS[opcao],eid=eid,
                    recibo="Pendente",dados={"autor":d["autor"],"descartavel":item.get("descartavel",False),
                    "descarte_ao_alterar":item.get("descarte_ao_alterar",False),
                    "alvo":item.get("alvo_descarte"),"hash_enquete":row["mensagem"]})
            else:
                q(
                    "UPDATE consultas SET resposta=?,atualizado=? WHERE id=? AND atualizado<?",
                    (RESPOSTAS[opcao], stamp, row["id"], stamp),
                )
        return dict(aceita=True)


def exibir(row):
    item = read(row)
    return dict(
        id=row["id"],
        envio=row["envio"],
        resposta=row["resposta"],
        atualizado=row["atualizado"],
        descartavel=item.get("descartavel",False),
        descarte_ao_alterar=item.get("descarte_ao_alterar",False),
        falha_etapa=item.get("falha_etapa"),falha_causa=item.get("falha_causa"),
        tentavel=row["envio"]=="Falhou" and row["mensagem"] is None and row["resposta"]=="Aguardando" and row["horario"]>now() and item.get("falha_etapa")!="envio",
        reabrivel= item["modo"]=="enquete" and row["envio"]=="Enviado" and row["resposta"]!="Aguardando" and row["horario"]>now(),
        renovavel= row["envio"] == "Expirado" and row["reclamado"] is None and row["horario"] > now(),
        **{k: item[k] for k in ("nome", "telefone", "data", "hora", "modo")},
    )


def proxima(q):
    recibo=proximo_recibo(q)
    if recibo:
        return recibo
    row = q(
        """UPDATE consultas SET envio='Enviando',reclamado=? WHERE id=(
          SELECT id FROM consultas WHERE envio='Na fila' AND horario>? AND criado>=? ORDER BY horario,id LIMIT 1)
          AND envio='Na fila' RETURNING id,corpo""",
        (
            now(),
            now(),
            now() - 3600,
        ),
    ).fetchone()
    if not row:
        return "", 204
    item = read(row)
    return dict(
        id="agenda:" + row["id"],
        telefone=item["telefone"],
        nome=item["nome"],
        texto=item["pergunta"],
        modo=item["modo"],
        descartavel=item.get("descartavel",False),
        descarte_ao_alterar=item.get("descarte_ao_alterar",False),
        opcoes=OPCOES,
        ciclo_enquete=item.get("ciclo_enquete"),
    )


def resultado(q, d):
    codigo = d["id"].split(":", 1)[1]
    r = q("SELECT * FROM consultas WHERE id=?", (codigo,)).fetchone()
    if not r or r["envio"] != "Enviando":
        return
    item = read(r)
    if item.get("ciclo_enquete") and d.get("ciclo_enquete") != item["ciclo_enquete"]:
        return
    estado = {"Enviada": "Enviado", "Sem confirmação": "Verificar envio"}.get(
        d["estado"], d["estado"]
    )
    if d.get("falha_etapa") in ("destinatario","preparacao","envio"):
        item["falha_etapa"]=d["falha_etapa"]
        if d.get("falha_causa") in ("contexto","rede","tempo_limite","modulo_whatsapp","resultado_invalido","outro","interrompido"):
            item["falha_causa"]=d["falha_causa"]
    else:
        item.pop("falha_etapa",None)
        item.pop("falha_causa",None)
    item["ids"] = [
        v
        for v in d.get("ids", [])
        if isinstance(v, str) and re.fullmatch("[0-9]+@(lid|c[.]us)", v)
    ]
    item["ids"].append(item["telefone"] + "@c.us")
    if item["modo"] == "links" and d.get("confirmacao_nome") is True:
        item["confirmacao_nome"] = True
    mid = ident("poll:" + d["enquete"]) if d.get("enquete") else None
    item.pop("alvo_descarte",None)
    if item["modo"]=="enquete" and item.get("descartavel") and mid and estado=="Enviado":
        serial=d.get("enquete_serial")
        match=re.fullmatch(r"true_([0-9]+@(?:c[.]us|lid))_([A-Za-z0-9-]{1,128})",serial) if isinstance(serial,str) else None
        if match and match[1] in item["ids"] and match[2]==d["enquete"]:
            item["alvo_descarte"]={"serial":serial,"chat":match[1],"id":match[2]}
    if item["modo"] == "enquete" and not mid and estado == "Enviado":
        estado = "Verificar envio"
    q(
        "UPDATE consultas SET envio=?,corpo=?,mensagem=? WHERE id=? AND envio='Enviando'",
        (estado, seal(item), mid, codigo),
    )
