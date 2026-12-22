"""Teste isolado. Com --pg, requer pgserver e cria PostgreSQL temporário."""

import os, sys, secrets, tempfile
from pathlib import Path
from cryptography.fernet import Fernet
from werkzeug.security import generate_password_hash
from unittest.mock import patch
import dotenv
import psycopg
from psycopg.rows import dict_row


def testar():
    import armazenamento as a
    import painel as p

    a.init()
    p.app.testing = True
    c = p.app.test_client()

    def entrar(nome, senha):
        r = c.post(
            "/login", headers={"X-Login": "1"}, data={"usuario": nome, "senha": senha}
        )
        assert r.status_code == 204, r.status_code
        tok = p.sessions[c.get_cookie("painel_local").value]["csrf"]
        return {"X-Painel": tok}

    assert c.get("/").status_code == 302
    assert c.get("/ui/dados").status_code == 401
    assert c.post("/login", data={}).status_code == 403
    assert (
        c.post(
            "/login",
            headers={"X-Login": "1"},
            data={"usuario": "admin", "senha": "nao"},
        ).status_code
        == 401
    )
    assert c.post("/ponte/proxima").status_code == 401
    assert c.post("/ponte/diagnostico-descarte").status_code == 401
    h = entrar("leitor", viewer)
    assert c.get("/ui/dados", headers=h).status_code == 200
    for path in ("/ui/qr", "/ui/regra", "/ui/titular", "/ui/reabrir-consulta", "/ui/historico-consulta"):
        assert c.post(path, headers=h, json={}).status_code == 403
    assert c.get("/ui/consultas", headers=h).status_code == 403
    h = entrar("admin", admin)
    assert c.get("/").status_code == 200
    assert c.get("/ui/dados").status_code == 403
    b = {"Authorization": "Bearer " + p.KEY}
    assert c.get("/ui/dados", headers=b).status_code == 403
    assert c.post("/ponte/qr", json={"codigo": "teste"}, headers=b).status_code == 204
    assert c.post("/ui/qr", json={"senha": "incorreta"}, headers=h).status_code == 403
    assert c.post("/ui/qr", json={"senha": admin}, headers=h).data.startswith(
        b"\x89PNG"
    )
    r = dict(
        frase="problema",
        telefone="remetente",
        texto="Aguarde!",
        ativa=True,
        contem=True,
    )
    assert c.post("/ui/regra", json=r, headers=h).status_code == 204
    for contato in ("111@lid", "222@c.us"):
        msg = dict(
            remetente=contato,
            titulo="Exemplo",
            conversa=contato,
            conteudo="Um PROBLEMA sigiloso",
            id=contato,
            data="2026-10-01",
        )
        for i in range(2):
            assert c.post("/mensagens", json=msg, headers=b).status_code == 202
        job = c.post("/ponte/proxima", headers=b).json
        assert job["telefone"] == contato and job["texto"] == "Aguarde!"
        assert (
            c.post(
                "/ponte/resultado", headers=b, json=dict(id=job["id"], estado="Enviada")
            ).status_code
            == 204
        )
        assert c.post("/ponte/proxima", headers=b).status_code == 204
        for ok in (True, False):
            assert (
                c.post("/ponte/saudacao", json={"contato": contato}, headers=b).json[
                    "permitido"
                ]
                == ok
            )
    assert len(c.get("/ui/dados", headers=h).json["mensagens"]) == 2
    with a.db() as q:
        assert all(
            "sigiloso" not in row["corpo"] for row in q("SELECT corpo FROM mensagens")
        )
    for acao in ("exportar", "apagar"):
        assert (
            c.post(
                "/ui/titular",
                headers=h,
                json=dict(remetente=contato, acao=acao, senha=admin),
            ).json["total"]
            == 1
        )
    assert len(c.get("/ui/dados", headers=h).json["mensagens"]) == 1
    with a.db() as q:
        q("UPDATE mensagens SET criado=1")
    a.purge()
    with a.db() as q:
        assert not q("SELECT * FROM mensagens").fetchone()
    from datetime import datetime, timedelta
    from consultas import ZONE

    day = (datetime.now(ZONE) + timedelta(days=2)).strftime("%d/%m/%Y")
    csv = (
        "nome;telefone;data;hora\nAna;5511999990001;"
        + day
        + ";09:30\nAna;5511999990001;"
        + day
        + ";14:00"
    )
    batch = dict(csv=csv, modo="links", enviar=True, autorizado=True)
    assert (
        c.post(
            "/ui/importar", headers=h, json=dict(batch, autorizado=False)
        ).status_code
        == 400
    )
    assert (
        c.post(
            "/ui/importar",
            headers=h,
            json=dict(batch, csv=csv.replace("14:00", "09:30")),
        ).status_code
        == 400
    )
    assert (
        c.post("/ui/importar", headers=h, json=dict(batch, enviar=False)).json["itens"][
            0
        ]["hora"]
        == "09:30"
    )
    assert c.get("/ui/consultas", headers=h).json["itens"] == []
    assert c.post("/ui/importar", headers=h, json=batch).json["total"] == 2
    assert c.post("/ui/importar", headers=h, json=batch).json["total"] == 0
    assert (
        c.post(
            "/ui/importar",
            headers=h,
            json=dict(
                batch,
                modo="enquete",
                csv=csv.splitlines()[0] + "\nBia;5511999990002;" + day + ";16:00",
            ),
        ).json["total"]
        == 1
    )
    for i in range(3):
        job = c.post("/ponte/proxima", headers=b, json={"agenda": True}).json
        assert job["id"].startswith("agenda:")
        out = dict(id=job["id"], ids=["999@lid"], estado="Enviada")
        evento = dict(autor="999@lid", opcao=i % 2, quando=p.now() * 1000 + i)
        if i == 2:
            out["enquete"] = evento["enquete"] = "poll3"
        else:
            evento["codigo"] = job["id"][7:]
        assert c.post("/ponte/resultado", json=out, headers=b).status_code == 204
        assert not c.post(
            "/ponte/retorno", json=dict(evento, autor="888@lid"), headers=b
        ).json["aceita"]
        assert c.post("/ponte/retorno", json=evento, headers=b).json["aceita"]
    assert [x["resposta"] for x in c.get("/ui/consultas", headers=h).json["itens"]] == [
        "Confirmada",
        "Não comparecerá",
        "Confirmada",
    ]
    # Enquete definitiva: primeira resposta, duplicidade, remoção e mudança.
    pid=job["id"][7:]
    assert c.post("/ponte/retorno",headers=b,json=evento).json["motivo"]=="duplicado"
    for op in (1,2):
        assert c.post("/ponte/retorno",headers=b,json=dict(evento,opcao=op,quando=p.now()*1000+40+op)).json["motivo"]=="bloqueado"
    with a.db() as q:
        assert q("SELECT resposta FROM consultas WHERE id=?",(pid,)).fetchone()["resposta"]=="Confirmada"
        assert q("SELECT COUNT(*) AS n FROM agenda_eventos WHERE consulta=? AND recibo='Pendente'",(pid,)).fetchone()["n"]==1
    recibo=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
    assert recibo["id"].startswith("recibo:") and recibo["telefone"]=="999@lid"
    assert "presença" in recibo["texto"]
    assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
    reabrir=dict(id=pid,motivo="Solicitação de teste",autorizado=True)
    assert c.post("/ui/reabrir-consulta",headers=h,json=reabrir).status_code==409
    assert c.post("/ponte/resultado",headers=b,json=dict(id=recibo["id"],estado="Enviada")).status_code==204
    assert c.post("/ponte/resultado",headers=b,json=dict(id=recibo["id"],estado="Falhou")).status_code==204
    assert c.post("/ui/reabrir-consulta",headers=h,json=dict(reabrir,autorizado=False)).status_code==400
    assert c.post("/ui/reabrir-consulta",headers=h,json=reabrir).status_code==204
    assert c.post("/ui/reabrir-consulta",headers=h,json=reabrir).status_code==409
    novo=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
    assert novo["id"]==job["id"] and novo["ciclo_enquete"]
    # Um resultado repetido da geração antiga não pode assumir a nova enquete.
    assert c.post("/ponte/resultado",headers=b,json=out).status_code==204
    with a.db() as q:
        assert q("SELECT envio FROM consultas WHERE id=?",(pid,)).fetchone()["envio"]=="Enviando"
    assert c.post("/ponte/resultado",headers=b,json=dict(id=novo["id"],estado="Enviada",ids=["999@lid"],enquete="poll4",ciclo_enquete=novo["ciclo_enquete"])).status_code==204
    assert not c.post("/ponte/retorno",headers=b,json=evento).json.get("aceita")
    novo_evento=dict(evento,enquete="poll4",opcao=2,quando=p.now()*1000+60)
    assert c.post("/ponte/retorno",headers=b,json=novo_evento).json["motivo"]=="bloqueado"
    assert c.post("/ponte/retorno",headers=b,json=dict(novo_evento,opcao=1,quando=p.now()*1000+61)).json["aceita"]
    assert c.post("/ponte/retorno",headers=b,json=dict(novo_evento,opcao=0,quando=p.now()*1000+62)).json["motivo"]=="bloqueado"
    with a.db() as q:
        assert q("SELECT resposta FROM consultas WHERE id=?",(pid,)).fetchone()["resposta"]=="Não comparecerá"
    recibo2=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
    assert recibo2["id"]!=recibo["id"] and "ausência" in recibo2["texto"]
    assert c.post("/ponte/resultado",headers=b,json=dict(id=recibo2["id"],estado="Sem confirmação")).status_code==204
    assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
    hist=c.post("/ui/historico-consulta",headers=h,json={"id":pid}).json["eventos"]
    assert len([r for r in hist if r["evento"]=="Primeira resposta"])==2
    assert any(r["evento"]=="Reabertura por admin" and r["motivo"]=="Solicitação de teste" for r in hist)
    assert any(r["recibo"]=="Verificar envio" for r in hist)
    # Exclusão da consulta remove os eventos correlatos (FK).
    with a.db() as q:
        q("DELETE FROM consultas WHERE id=?", (pid,))
        assert not q("SELECT 1 FROM agenda_eventos WHERE consulta=?",(pid,)).fetchone()
    # Enquete descartável: comprovante antes da tentativa, escopo e resultado incerto.
    for i in range(4):
        csv_desc="nome;telefone;data;hora\nPessoa Teste;5511999990020;"+day+f";20:{i:02d}"
        assert c.post("/ui/importar",headers=h,json=dict(batch,csv=csv_desc,modo="enquete_descartavel")).json["total"]==1
        j=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
        assert j["modo"]=="enquete" and j["descartavel"] is True
        mid=f"POLL{i}"
        alvo=f"true_2000@lid_{mid}"
        # Caso 3: serial pertence a contato diferente, nunca deve ser revogado.
        out=dict(id=j["id"],estado="Enviada",ids=["2000@lid"],enquete=mid,
                 enquete_serial=alvo if i!=3 else f"true_9999@lid_{mid}")
        assert c.post("/ponte/resultado",headers=b,json=out).status_code==204
        ev=dict(autor="2000@lid",enquete=mid,opcao=i%2,quando=p.now()*1000+90+i)
        assert c.post("/ponte/retorno",headers=b,json=ev).json["aceita"]
        assert c.post("/ponte/retorno",headers=b,json=ev).json["motivo"]=="duplicado"
        rec=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
        assert rec["id"].startswith("recibo:") and "Nome: Pessoa Teste" in rec["texto"] and "Data: "+day in rec["texto"]
        assert ("PRESENÇA CONFIRMADA" if i%2==0 else "AUSÊNCIA REGISTRADA") in rec["texto"]
        assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
        estado="Sem confirmação" if i==2 else "Enviada"
        assert c.post("/ponte/resultado",headers=b,json=dict(id=rec["id"],estado=estado)).status_code==204
        assert c.post("/ponte/resultado",headers=b,json=dict(id=rec["id"],estado=estado)).status_code==204
        if i<2:
            djob=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
            assert djob["id"].startswith("descarte:") and djob["acao"]=="descartar"
            assert djob["alvo"]==dict(serial=alvo,chat="2000@lid",id=mid)
            assert "2000@lid" in djob["aliases"]
            assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
            assert c.post("/ponte/resultado",headers=b,json=dict(id=djob["id"],estado="Solicitada" if i==0 else "Indisponível",
                motivo_descarte="comando_aceito" if i==0 else "revogacao_nao_permitida")).status_code==204
            if i==1:
                # Sondagem não reabre o descarte nem consome a fila.
                assert c.post("/ponte/diagnostico-descarte",headers=b).json["alvo"]==djob["alvo"]
                assert c.post("/ponte/diagnostico-descarte",headers=b).json["alvo"]==djob["alvo"]
        assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
        hist=c.post("/ui/historico-consulta",headers=h,json={"id":j["id"][7:]}).json["eventos"]
        des=[r for r in hist if r["evento"]=="Descarte de enquete"]
        assert len(des)==(0 if i==2 else 1)
        if i in (1,3): assert des[0]["recibo"]=="Indisponível"
        if i==1: assert des[0]["motivo"]=="revogacao_nao_permitida"
        if i==0: assert des[0]["recibo"]=="Solicitada"
        with a.db() as q:
            row=q("SELECT resposta FROM consultas WHERE id=?",(j["id"][7:],)).fetchone()
            assert row["resposta"]==("Confirmada" if i%2==0 else "Não comparecerá")
            q("DELETE FROM consultas WHERE id=?",(j["id"][7:],))
    # Descarte por alteração: antes/depois do comprovante, proteção contra
    # eventos antigos, repetidos e de terceiros, falha e reabertura.
    for i in range(6):
        csv_alt="nome;telefone;data;hora\nPessoa Teste;5511999990021;"+day+f";21:{i:02d}"
        assert c.post("/ui/importar",headers=h,json=dict(batch,csv=csv_alt,modo="enquete_ao_alterar")).json["total"]==1
        j=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
        assert j["modo"]=="enquete" and j["descartavel"] and j["descarte_ao_alterar"]
        rid=j["id"][7:]
        mid=f"ALTERAR{i}"
        alvo=f"true_2100@lid_{mid}"
        out=dict(id=j["id"],estado="Enviada",ids=["2100@lid"],enquete=mid,
                 enquete_serial=alvo if i!=4 else f"true_9999@lid_{mid}")
        assert c.post("/ponte/resultado",headers=b,json=out).status_code==204
        ev=dict(autor="2100@lid",enquete=mid,opcao=i%2,quando=p.now()*1000+300)
        def voto(**kw):
            return c.post("/ponte/retorno",headers=b,json=ev|kw).json
        assert not voto(opcao=2,quando=ev["quando"]-10).get("gatilho_descarte")
        assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
        assert voto()["aceita"]
        assert voto()["motivo"]=="duplicado"
        assert not voto(quando=ev["quando"]+1).get("gatilho_descarte")
        assert not voto(opcao=1-ev["opcao"],quando=ev["quando"]-1).get("gatilho_descarte")
        assert not voto(opcao=2,autor="9999@lid",quando=ev["quando"]+2).get("aceita")
        rec=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
        assert rec["id"].startswith("recibo:") and "Nome: Pessoa Teste" in rec["texto"]
        alteracao=dict(opcao=2 if i==1 else 1-ev["opcao"],quando=ev["quando"]+3)
        if i in (1,2,5):
            assert voto(**alteracao)["gatilho_descarte"] is True
            assert voto(**alteracao)["motivo"]=="duplicado"
            assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
        estado="Sem confirmação" if i==2 else "Enviada"
        assert c.post("/ponte/resultado",headers=b,json=dict(id=rec["id"],estado=estado)).status_code==204
        if i in (0,3,4):
            assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
            assert voto(**alteracao)["gatilho_descarte"] is True
        assert not voto(opcao=2,quando=ev["quando"]+4).get("gatilho_descarte")
        if i==5:
            # Reabrir cancela o descarte pendente e invalida o poll antigo.
            assert c.post("/ui/reabrir-consulta",headers=h,json=dict(id=rid,motivo="Teste",autorizado=True)).status_code==204
            novo=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
            assert novo["id"]==j["id"] and novo["descarte_ao_alterar"] and novo["ciclo_enquete"]
            assert not voto(opcao=2,quando=ev["quando"]+5).get("aceita")
            assert c.post("/ponte/resultado",headers=b,json=dict(out,enquete="NOVO",enquete_serial="true_2100@lid_NOVO",ciclo_enquete=novo["ciclo_enquete"])).status_code==204
            ev=dict(ev,enquete="NOVO",quando=ev["quando"]+6)
            assert voto()["aceita"]
            rec2=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
            assert c.post("/ponte/resultado",headers=b,json=dict(id=rec2["id"],estado="Enviada")).status_code==204
            assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
            assert voto(opcao=2,quando=ev["quando"]+1)["gatilho_descarte"]
        if i in (0,1,3,5):
            djob=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
            assert djob["acao"]=="descartar"
            assert djob["alvo"]["serial"]==("true_2100@lid_NOVO" if i==5 else alvo)
            assert c.post("/ponte/resultado",headers=b,json=dict(id=djob["id"],estado="Verificar exclusão" if i==3 else "Solicitada")).status_code==204
        assert not voto(opcao=2,quando=ev["quando"]+8).get("gatilho_descarte")
        assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
        hist=c.post("/ui/historico-consulta",headers=h,json={"id":rid}).json["eventos"]
        assert sum(r["evento"]=="Descarte por alteração acionado" for r in hist)==(2 if i==5 else 1)
        des=[r["recibo"] for r in hist if r["evento"]=="Descarte de enquete"]
        assert sorted(des)==sorted({0:["Solicitada"],1:["Solicitada"],2:[],3:["Verificar exclusão"],4:["Indisponível"],5:["Cancelado","Solicitada"]}[i])
        with a.db() as q:
            assert q("SELECT resposta FROM consultas WHERE id=?",(rid,)).fetchone()["resposta"]==("Confirmada" if i%2==0 else "Não comparecerá")
            q("DELETE FROM consultas WHERE id=?",(rid,))
    print("Descarte por alteração: seis cenários simulados validados.")
    # Recuperação explícita de falha anterior ao envio; nunca reenvio de resultado incerto.
    csv_falha="nome;telefone;data;hora\nPessoa Teste;5511999990030;"+day+";20:30"
    assert c.post("/ui/importar",headers=h,json=dict(batch,csv=csv_falha,modo="enquete_descartavel")).json["total"]==1
    j=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
    assert c.post("/ponte/resultado",headers=b,json=dict(id=j["id"],estado="Falhou",falha_etapa="destinatario",falha_causa="modulo_whatsapp")).status_code==204
    rid=j["id"][7:]
    item=next(x for x in c.get("/ui/consultas",headers=h).json["itens"] if x["id"]==rid)
    assert item["tentavel"] and item["falha_etapa"]=="destinatario"
    assert c.post("/ui/tentar-novamente",headers=h,json={"id":rid}).status_code==400
    assert c.post("/ui/tentar-novamente",headers=h,json={"id":rid,"autorizado":True}).status_code==204
    assert c.post("/ui/tentar-novamente",headers=h,json={"id":rid,"autorizado":True}).status_code==409
    j2=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
    assert j2["id"]==j["id"] and j2["descartavel"] and j2["ciclo_enquete"]
    assert c.post("/ponte/resultado",headers=b,json=dict(id=j2["id"],estado="Sem confirmação",ciclo_enquete=j2["ciclo_enquete"],falha_etapa="envio",falha_causa="tempo_limite")).status_code==204
    assert c.post("/ui/tentar-novamente",headers=h,json={"id":rid,"autorizado":True}).status_code==409
    with a.db() as q:
        q("DELETE FROM consultas WHERE id=?",(rid,))
    # Confirmação nominal: autor correto, nome correto e consulta única.
    csv_nome = "nome;telefone;data;hora\nPessoa Teste;5511999990010;" + day + ";18:30"
    assert c.post("/ui/importar",headers=h,json=dict(batch,csv=csv_nome)).json["total"]==1
    job_nome=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
    assert job_nome["nome"]=="Pessoa Teste"
    evento=dict(nome_confirmacao="Pessoa Teste", autor="1000@lid",opcao=0,quando=p.now()*1000+10)
    assert c.post("/ponte/retorno",json=evento,headers=b).json["repetir"]
    assert c.post("/ponte/resultado",headers=b,json=dict(id=job_nome["id"],ids=["1000@lid"],estado="Enviada",confirmacao_nome=True)).status_code==204
    assert not c.post("/ponte/retorno",headers=b,json=dict(evento,autor="9999@lid")).json["aceita"]
    assert not c.post("/ponte/retorno",headers=b,json=dict(evento,nome_confirmacao="Outro Nome")).json["aceita"]
    assert c.post("/ponte/retorno",headers=b,json=evento).json["aceita"]
    with a.db() as q:
        assert q("SELECT resposta FROM consultas WHERE id=?",(job_nome["id"][7:],)).fetchone()["resposta"]=="Confirmada"
    # Segundo compromisso do mesmo destinatário/nome: não confirma o errado.
    assert c.post("/ui/importar",headers=h,json=dict(batch,csv=csv_nome.replace("18:30","19:30"))).json["total"]==1
    job2=c.post("/ponte/proxima",headers=b,json={"agenda":True}).json
    assert c.post("/ponte/retorno",headers=b,json=evento).json["repetir"]
    assert c.post("/ponte/resultado",headers=b,json=dict(id=job2["id"],ids=["1000@lid"],estado="Enviada",confirmacao_nome=True)).status_code==204
    r=c.post("/ponte/retorno",headers=b,json=dict(evento,quando=p.now()*1000+20)).json
    assert not r["aceita"] and r["motivo"]=="ambiguo"
    with a.db() as q:
        assert q("SELECT resposta FROM consultas WHERE id=?",(job2["id"][7:],)).fetchone()["resposta"]=="Aguardando"
    # Links antigos e recusa com código continuam válidos mesmo com múltiplas consultas.
    assert c.post("/ponte/retorno",headers=b,json=dict(codigo=job2["id"][7:],autor="1000@lid",opcao=1,quando=p.now()*1000+30)).json["aceita"]
    # Novos testes de fila: diagnóstico não consome, renovação exige autorização,
    # retirada usa o instante da retirada, sem reenvio em caso de resultado incerto.
    csv2 = "nome;telefone;data;hora\nTeste;5511999990003;" + day + ";17:00"
    assert c.post("/ui/importar", headers=h, json=dict(batch, csv=csv2)).json["total"] == 1
    assert c.post("/ponte/status").status_code == 401
    assert c.post("/ponte/status", headers=b).json["agenda"]["Na fila"] == 1
    with a.db() as q:
        q("UPDATE consultas SET criado=? WHERE envio='Na fila'", (p.now()-3700,))
    a.purge()
    expired = next(x for x in c.get("/ui/consultas", headers=h).json["itens"] if x["envio"]=="Expirado")
    assert expired["renovavel"]
    assert c.post("/ui/renovar", headers=h, json={"id":expired["id"]}).status_code==400
    assert c.post("/ui/renovar", headers=h, json={"id":expired["id"],"autorizado":True}).status_code==204
    assert c.post("/ui/renovar", headers=h, json={"id":expired["id"],"autorizado":True}).status_code==409
    # Uma resposta automática pendente não deve impedir a prioridade solicitada da agenda.
    msg = dict(remetente="333@lid",titulo="Teste",conversa="333@lid",
               conteudo="problema",id="fila-teste",data="2026-10-01")
    assert c.post("/mensagens",json=msg,headers=b).status_code==202
    job = c.post("/ponte/proxima",headers=b,json={"agenda":True,"preferir_agenda":True}).json
    assert job["id"]=="agenda:"+expired["id"]
    with a.db() as q:
        q("UPDATE consultas SET criado=? WHERE id=?", (p.now()-3800,expired["id"]))
    a.purge()
    with a.db() as q:
        assert q("SELECT envio FROM consultas WHERE id=?", (expired["id"],)).fetchone()["envio"]=="Enviando"
        q("UPDATE consultas SET reclamado=? WHERE id=?", (p.now()-901,expired["id"]))
    a.purge()
    with a.db() as q:
        assert q("SELECT envio FROM consultas WHERE id=?", (expired["id"],)).fetchone()["envio"]=="Verificar envio"
    assert c.post("/ui/renovar",headers=h,json={"id":expired["id"],"autorizado":True}).status_code==409
    assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).json["telefone"]=="333@lid"
    assert c.post("/ponte/proxima",headers=b,json={"agenda":True}).status_code==204
    assert c.post("/ui/sair", headers=h).status_code == 204
    assert c.get("/ui/dados", headers=h).status_code == 401
    for i in range(11):
        res = c.post(
            "/login",
            headers={"X-Login": "1"},
            data={"usuario": "admin", "senha": "erro"},
        )
    assert res.status_code == 429
    print("Testes concluídos", "PostgreSQL" if a.PG else "SQLite")


if __name__ == "__main__":
    admin, viewer = secrets.token_hex(18), secrets.token_hex(18)
    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.object(dotenv, "load_dotenv", lambda *a, **kw: False),
    ):
        for name in ("PGHOST", "RENDER", "NUVEM", "URL_GESTAO"):
            os.environ.pop(name, None)
        os.environ.update(
            ADMIN_HASH=generate_password_hash(admin),
            LEITOR_HASH=generate_password_hash(viewer),
            PONTE_TOKEN=secrets.token_hex(32),
            CHAVE_DADOS=Fernet.generate_key().decode(),
        )
        import armazenamento as a

        assert not a.PG
        a.LOCAL = Path(tmp) / "teste.db"
        if "--pg" in sys.argv:
            import pgserver

            with pgserver.get_server(Path(tmp) / "pg") as server:
                uri = server.get_uri()
                with psycopg.connect(uri, autocommit=True) as conn:
                    conn.execute((a.ROOT / "supabase.sql").read_text())
                    conn.execute("CREATE ROLE fora")
                    conn.execute("SET ROLE fora")
                    assert not conn.execute(
                        "SELECT has_schema_privilege('zap_privado','USAGE')"
                    ).fetchone()[0]

                def con():
                    c = psycopg.connect(uri, row_factory=dict_row)
                    c.execute("SET ROLE zap_app")
                    return c

                a.PG = True
                a.postgres = con
                testar()
        else:
            import sqlite3
            from contextlib import closing
            with closing(sqlite3.connect(a.LOCAL)) as con, con:
                sql = (a.ROOT / "esquema.sql").read_text(encoding="utf8")
                con.executescript(sql.split("CREATE TABLE IF NOT EXISTS agenda_eventos")[0].replace(", reclamado BIGINT", ""))
            testar()

