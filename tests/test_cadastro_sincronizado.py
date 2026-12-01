from app.models import Sessao, Usuario
from tests.conftest import cadastrar, csrf_de, entrar


def _importado(db, nome, whatsapp, email=None, origem="theravus"):
    gui = db.query(Usuario).filter_by(email="gesteves@escutanexo.com").one()
    u = Usuario(nome=nome, whatsapp=whatsapp, email=email, papel="paciente", origem=origem,
                profissional_id=gui.profissional_id, situacao="ativo")
    db.add(u)
    db.commit()
    return u


def test_cadastro_junta_com_paciente_importado_pelo_telefone(client, db):
    antigo = _importado(db, "Ana Paula Souza", "553188887777")  # sem o 9
    r = cadastrar(client, email="ana@exemplo.com", nome="Ana Teste")  # (31) 98888-7777
    assert r.status_code == 303
    db.expire_all()
    pacientes = db.query(Usuario).filter(Usuario.nome.like("Ana%")).all()
    assert len(pacientes) == 1 and pacientes[0].id == antigo.id
    assert pacientes[0].email == "ana@exemplo.com" and pacientes[0].senha_hash


def test_mesmo_telefone_outro_nome_fica_para_conferir_e_admin_junta(client, db):
    from datetime import datetime, timezone
    antigo = _importado(db, "Carlos Lima", "5531988887777")
    antigo_id = antigo.id
    db.add(Sessao(profissional_id=antigo.profissional_id, paciente_id=antigo.id,
                  inicio=datetime(2026, 12, 20, 13, tzinfo=timezone.utc), fim=datetime(2026, 12, 20, 13, 50, tzinfo=timezone.utc)))
    db.commit()
    cadastrar(client, email="ana@exemplo.com", nome="Ana Teste")
    db.expire_all()
    nova = db.query(Usuario).filter_by(email="ana@exemplo.com").one()
    assert nova.id != antigo_id and nova.possivel_duplicado_de == antigo_id
    nova_id = nova.id
    client.cookies.clear()
    entrar(client, "gesteves@escutanexo.com", "SenhaGui123")
    r = client.get(f"/admin/pacientes/{nova_id}")
    assert "Pode ser a mesma pessoa" in r.text
    token = csrf_de(client, f"/admin/pacientes/{nova_id}")
    client.post(f"/admin/pacientes/{nova_id}", data={"csrf": token, "acao": "juntar", "outro_id": antigo_id})
    db.expunge_all()
    assert db.get(Usuario, antigo_id) is None
    assert db.query(Sessao).filter_by(paciente_id=nova_id).count() == 1


def test_responsavel_financeiro_no_cadastro(client, db):
    token = csrf_de(client, "/cadastro")
    client.post("/cadastro", data={
        "csrf": token, "nome": "Lia Teste", "email": "lia@exemplo.com", "whatsapp": "(31) 97777-1111", "cpf": "",
        "profissional": "guilhermesteves", "senha": "abc12345", "confirmar": "abc12345", "maior_idade": "1", "termos": "1",
        "tem_responsavel": "1", "resp_nome": "Marta Teste", "resp_parentesco": "mãe", "resp_cpf": "52998224725"},
        follow_redirects=False)
    u = db.query(Usuario).filter_by(email="lia@exemplo.com").one()
    assert u.resp_nome == "Marta Teste" and u.resp_cpf == "52998224725" and u.resp_parentesco == "mãe"
