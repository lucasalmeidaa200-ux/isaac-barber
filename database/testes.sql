-- =====================================================================
-- TESTES das regras do banco
-- Rode UM BLOCO por vez: selecione o bloco e aperte F5 no Query Tool.
-- Os blocos marcados "DEVE FALHAR" precisam dar ERRO. Isso é o esperado!
-- Datas usadas: 13/10/2026 = terça | 17/10/2026 = sábado | 19/10/2026 = segunda
-- =====================================================================

-- 0) Cria 2 clientes de teste
INSERT INTO usuarios (nome, email, cpf, senha_hash, cep, rua, numero, bairro, cidade, uf) VALUES
 ('Teste Um',   'teste1@email.com', '52998224725', 'hash-falso', '01001000', 'Praça da Sé', '100', 'Sé', 'São Paulo', 'SP'),
 ('Teste Dois', 'teste2@email.com', '11144477735', 'hash-falso', '01001000', 'Praça da Sé', '200', 'Sé', 'São Paulo', 'SP');

-- 1) DEVE FUNCIONAR: terça 14h, 1 pessoa
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste1@email.com'), 1, '2026-10-13', 14, 1, 50);

-- 2) DEVE FALHAR (agend_um_por_dia): mesmo cliente, mesmo dia, outro horário
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste1@email.com'), 1, '2026-10-13', 16, 1, 50);

-- 3) DEVE FALHAR (agend_sem_sobreposicao): outro cliente, mesmo horário já ocupado
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste2@email.com'), 1, '2026-10-13', 14, 1, 50);

-- 4) DEVE FALHAR (agend_horario_valido): terça 12h é horário de almoço
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste2@email.com'), 1, '2026-10-13', 12, 1, 50);

-- 5) DEVE FALHAR (agend_horario_valido): 2 pessoas às 11h invadiriam o almoço
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste2@email.com'), 1, '2026-10-13', 11, 2, 100);

-- 6) DEVE FALHAR (agend_horario_valido): 2 pessoas às 18h (última hora da terça)
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste2@email.com'), 1, '2026-10-13', 18, 2, 100);

-- 7) DEVE FUNCIONAR: sábado 12h (sábado não tem almoço)
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste2@email.com'), 1, '2026-10-17', 12, 1, 50);

-- 8) DEVE FALHAR (agend_horario_valido): sábado 14h com 2 pessoas (passaria das 15h)
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste1@email.com'), 1, '2026-10-17', 14, 2, 100);

-- 9) DEVE FALHAR (agend_horario_valido): segunda-feira é fechado
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste1@email.com'), 1, '2026-10-19', 10, 1, 50);

-- 10) Cancela o agendamento do teste1 (terça 14h)... 
UPDATE agendamentos SET status = 'cancelado', cancelado_em = now()
WHERE usuario_id = (SELECT id FROM usuarios WHERE email='teste1@email.com') AND data = '2026-10-13';

-- 11) ...e agora o horário volta a ficar livre. DEVE FUNCIONAR:
INSERT INTO agendamentos (usuario_id, servico_id, data, hora_inicio, pessoas, valor_total)
VALUES ((SELECT id FROM usuarios WHERE email='teste2@email.com'), 1, '2026-10-13', 14, 1, 50);

-- 12) Veja o resultado
SELECT u.nome, a.data, a.hora_inicio, a.pessoas, a.status
FROM agendamentos a JOIN usuarios u ON u.id = a.usuario_id
ORDER BY a.data, a.hora_inicio;

-- 13) LIMPEZA (apaga os dados de teste)
DELETE FROM agendamentos WHERE usuario_id IN (SELECT id FROM usuarios WHERE email LIKE 'teste%@email.com');
DELETE FROM usuarios WHERE email LIKE 'teste%@email.com';
