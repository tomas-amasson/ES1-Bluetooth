CREATE TABLE IF NOT EXISTS base_institucional (
    ra TEXT PRIMARY KEY,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    perfil TEXT NOT NULL CHECK (perfil IN ('aluno', 'professor', 'administrador')),
    siape TEXT UNIQUE,
    senha_hash TEXT NOT NULL,
    ativo INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1))
);

CREATE TABLE IF NOT EXISTS usuarios (
    ra TEXT PRIMARY KEY REFERENCES base_institucional(ra),
    vinculado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tentativas_login (
    ra TEXT PRIMARY KEY,
    falhas INTEGER NOT NULL,
    bloqueado_ate TEXT
);

CREATE TABLE IF NOT EXISTS disciplinas (
    id INTEGER PRIMARY KEY,
    codigo TEXT COLLATE NOCASE NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    ativa INTEGER NOT NULL DEFAULT 1 CHECK (ativa IN (0, 1))
);

CREATE TABLE IF NOT EXISTS turmas (
    id INTEGER PRIMARY KEY,
    disciplina_id INTEGER NOT NULL REFERENCES disciplinas(id),
    codigo TEXT COLLATE NOCASE NOT NULL,
    semestre TEXT NOT NULL,
    professor_ra TEXT NOT NULL REFERENCES base_institucional(ra),
    ativa INTEGER NOT NULL DEFAULT 1 CHECK (ativa IN (0, 1)),
    UNIQUE (disciplina_id, codigo, semestre)
);

CREATE TABLE IF NOT EXISTS matriculas_turma (
    turma_id INTEGER NOT NULL REFERENCES turmas(id),
    aluno_ra TEXT NOT NULL REFERENCES base_institucional(ra),
    PRIMARY KEY (turma_id, aluno_ra)
);

CREATE TABLE IF NOT EXISTS aulas (
    id INTEGER PRIMARY KEY,
    turma_id INTEGER NOT NULL REFERENCES turmas(id),
    dia TEXT NOT NULL,
    horario_inicio TEXT NOT NULL,
    horario_fim TEXT NOT NULL CHECK (horario_fim > horario_inicio),
    estado TEXT NOT NULL DEFAULT 'AGENDADA'
        CHECK (estado IN ('AGENDADA', 'INICIADA', 'ENCERRADA', 'CANCELADA'))
);

CREATE INDEX IF NOT EXISTS aulas_turma_dia ON aulas(turma_id, dia, horario_inicio);

CREATE TABLE IF NOT EXISTS inscricoes_aula (
    aula_id INTEGER NOT NULL REFERENCES aulas(id),
    aluno_ra TEXT NOT NULL REFERENCES base_institucional(ra),
    PRIMARY KEY (aula_id, aluno_ra)
);

CREATE TABLE IF NOT EXISTS salas_virtuais (
    aula_id INTEGER PRIMARY KEY REFERENCES aulas(id),
    professor_ra TEXT NOT NULL REFERENCES base_institucional(ra),
    aberta_em TEXT NOT NULL,
    encerrada_em TEXT,
    emissao_simulada INTEGER NOT NULL DEFAULT 0 CHECK (emissao_simulada IN (0, 1))
);

CREATE UNIQUE INDEX IF NOT EXISTS sala_ativa_professor
    ON salas_virtuais(professor_ra) WHERE encerrada_em IS NULL;

CREATE TABLE IF NOT EXISTS sessoes_presenca (
    aula_id INTEGER NOT NULL REFERENCES salas_virtuais(aula_id),
    aluno_ra TEXT NOT NULL REFERENCES base_institucional(ra),
    entrada_em TEXT NOT NULL,
    saida_em TEXT,
    resposta_simulada INTEGER NOT NULL DEFAULT 0 CHECK (resposta_simulada IN (0, 1)),
    PRIMARY KEY (aula_id, aluno_ra),
    FOREIGN KEY (aula_id, aluno_ra) REFERENCES inscricoes_aula(aula_id, aluno_ra)
);

CREATE TABLE IF NOT EXISTS resultados_presenca (
    aula_id INTEGER NOT NULL REFERENCES salas_virtuais(aula_id),
    aluno_ra TEXT NOT NULL REFERENCES base_institucional(ra),
    segundos INTEGER NOT NULL,
    percentual REAL NOT NULL,
    presente INTEGER NOT NULL CHECK (presente IN (0, 1)),
    PRIMARY KEY (aula_id, aluno_ra),
    FOREIGN KEY (aula_id, aluno_ra) REFERENCES inscricoes_aula(aula_id, aluno_ra)
);

CREATE TABLE IF NOT EXISTS notificacoes (
    aula_id INTEGER NOT NULL REFERENCES aulas(id),
    aluno_ra TEXT NOT NULL REFERENCES base_institucional(ra),
    tipo TEXT NOT NULL,
    criada_em TEXT NOT NULL,
    PRIMARY KEY (aula_id, aluno_ra, tipo),
    FOREIGN KEY (aula_id, aluno_ra) REFERENCES inscricoes_aula(aula_id, aluno_ra)
);

-- Inclui matrículas feitas durante aulas que já estavam abertas em bases antigas.
INSERT OR IGNORE INTO inscricoes_aula (aula_id, aluno_ra)
SELECT a.id, m.aluno_ra
FROM aulas a JOIN matriculas_turma m ON m.turma_id = a.turma_id
WHERE a.estado = 'INICIADA';
