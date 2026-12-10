-- =====================================================================
-- ISAAC BARBER - Banco de dados (PostgreSQL)
-- Execute este arquivo inteiro no banco "isaac_barber" (Query Tool do pgAdmin)
-- =====================================================================

-- Extensão necessária para impedir horários sobrepostos
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- ---------------------------------------------------------------------
-- USUÁRIOS (clientes e o barbeiro)
-- ---------------------------------------------------------------------
CREATE TABLE usuarios (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome        VARCHAR(120) NOT NULL,
    email       VARCHAR(160) NOT NULL,
    cpf         CHAR(11),
    senha_hash  TEXT,                                    -- nunca guardamos a senha, só o hash
    provedor    VARCHAR(10)  NOT NULL DEFAULT 'local',   -- 'local' ou 'google'
    google_id   VARCHAR(64),
    papel       VARCHAR(10)  NOT NULL DEFAULT 'cliente', -- 'cliente' ou 'barbeiro'
    cep         CHAR(8),
    rua         VARCHAR(120),
    numero      VARCHAR(10),
    bairro      VARCHAR(80),
    cidade      VARCHAR(80),
    uf          CHAR(2),
    criado_em   TIMESTAMPTZ  NOT NULL DEFAULT now(),

    CONSTRAINT usuarios_email_unico  UNIQUE (email),
    CONSTRAINT usuarios_cpf_unico    UNIQUE (cpf),
    CONSTRAINT usuarios_google_unico UNIQUE (google_id),
    CONSTRAINT usuarios_email_minusculo CHECK (email = lower(email)),
    CONSTRAINT usuarios_provedor_valido CHECK (provedor IN ('local', 'google')),
    CONSTRAINT usuarios_papel_valido    CHECK (papel IN ('cliente', 'barbeiro')),
    CONSTRAINT usuarios_cpf_formato     CHECK (cpf IS NULL OR cpf ~ '^[0-9]{11}$'),
    CONSTRAINT usuarios_cep_formato     CHECK (cep IS NULL OR cep ~ '^[0-9]{8}$'),
    -- cadastro feito no app (sem Google) exige senha, CPF e endereço completo
    CONSTRAINT usuarios_local_completo CHECK (
        provedor <> 'local' OR (
            senha_hash IS NOT NULL AND cpf IS NOT NULL AND cep IS NOT NULL
            AND rua IS NOT NULL AND numero IS NOT NULL AND bairro IS NOT NULL
            AND cidade IS NOT NULL AND uf IS NOT NULL
        )
    )
);

-- ---------------------------------------------------------------------
-- SERVIÇOS
-- ---------------------------------------------------------------------
CREATE TABLE servicos (
    id     INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome   VARCHAR(60)   NOT NULL UNIQUE,
    preco  NUMERIC(8,2)  NOT NULL CHECK (preco > 0),
    ativo  BOOLEAN       NOT NULL DEFAULT TRUE
);

INSERT INTO servicos (nome, preco) VALUES
    ('Corte simples',                      50.00),
    ('Corte com penteado',                 60.00),
    ('Corte completo (barba e penteado)',  70.00),
    ('Somente barba',                      20.00),
    ('Plano mensal',                      200.00);

-- ---------------------------------------------------------------------
-- AGENDAMENTOS
-- hora_inicio = hora cheia em que começa (ex.: 14 = 14h às 15h)
-- pessoas = 1 ou 2 (2 pessoas ocupam 2 horas seguidas)
-- ---------------------------------------------------------------------
CREATE TABLE agendamentos (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id    BIGINT       NOT NULL REFERENCES usuarios(id),
    servico_id    INT          NOT NULL REFERENCES servicos(id),
    data          DATE         NOT NULL,
    hora_inicio   SMALLINT     NOT NULL,
    pessoas       SMALLINT     NOT NULL DEFAULT 1,
    valor_total   NUMERIC(8,2) NOT NULL CHECK (valor_total >= 0),
    status        VARCHAR(10)  NOT NULL DEFAULT 'ativo',
    criado_em     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    cancelado_em  TIMESTAMPTZ,

    CONSTRAINT agend_pessoas_validas CHECK (pessoas IN (1, 2)),
    CONSTRAINT agend_status_valido   CHECK (status IN ('ativo', 'cancelado')),
    CONSTRAINT agend_cancelamento    CHECK ((status = 'cancelado') = (cancelado_em IS NOT NULL)),

    -- Horário de funcionamento:
    --   sábado (dow 6): 10h às 15h, sem almoço
    --   terça a sexta (dow 2 a 5): 10h às 19h, almoço das 12h às 13h
    --   segunda e domingo (dow 1 e 0): fechado
    -- A soma "hora_inicio + pessoas" impede 2 pessoas no último horário.
    CONSTRAINT agend_horario_valido CHECK (
        (EXTRACT(DOW FROM data) = 6
            AND hora_inicio BETWEEN 10 AND 14
            AND hora_inicio + pessoas <= 15)
        OR
        (EXTRACT(DOW FROM data) BETWEEN 2 AND 5
            AND hora_inicio BETWEEN 10 AND 18
            AND hora_inicio <> 12
            AND hora_inicio + pessoas <= 19
            AND NOT (hora_inicio < 12 AND hora_inicio + pessoas > 12))
    ),

    -- Nunca dois agendamentos ativos ocupando a mesma hora no mesmo dia
    CONSTRAINT agend_sem_sobreposicao EXCLUDE USING gist (
        data WITH =,
        int4range(hora_inicio::int, (hora_inicio + pessoas)::int) WITH &&
    ) WHERE (status = 'ativo')
);

-- Regra: no máximo 1 agendamento ativo por cliente por dia
CREATE UNIQUE INDEX agend_um_por_dia
    ON agendamentos (usuario_id, data)
    WHERE status = 'ativo';

CREATE INDEX agend_por_data ON agendamentos (data) WHERE status = 'ativo';

-- ---------------------------------------------------------------------
-- DIAS FECHADOS e AVISOS (usados pelo painel do barbeiro)
-- ---------------------------------------------------------------------
CREATE TABLE dias_fechados (
    data       DATE PRIMARY KEY,
    motivo     VARCHAR(200),
    criado_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE avisos (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    mensagem   VARCHAR(500) NOT NULL,
    criado_em  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- FERIADOS (cache da BrasilAPI, preenchido pelo back-end)
-- ---------------------------------------------------------------------
CREATE TABLE feriados (
    data  DATE PRIMARY KEY,
    nome  VARCHAR(100) NOT NULL
);

-- ---------------------------------------------------------------------
-- NOTIFICAÇÕES (agendamento e cancelamento)
-- ---------------------------------------------------------------------
CREATE TABLE notificacoes (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id  BIGINT       NOT NULL REFERENCES usuarios(id),
    mensagem    VARCHAR(300) NOT NULL,
    lida        BOOLEAN      NOT NULL DEFAULT FALSE,
    criado_em   TIMESTAMPTZ  NOT NULL DEFAULT now()
);
CREATE INDEX notif_por_usuario ON notificacoes (usuario_id, lida);
