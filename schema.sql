CREATE TYPE perfil_t AS ENUM ('produtor','comprador','gestor');
CREATE TYPE reserva_status_t AS ENUM ('pendente','concluido','cancelado');
CREATE TABLE usuario(
  id SERIAL PRIMARY KEY, nome TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
  senha_hash TEXT NOT NULL, perfil perfil_t NOT NULL, telefone TEXT,
  ativo BOOLEAN NOT NULL DEFAULT true, criado_em TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE produtor(
  usuario_id INT PRIMARY KEY REFERENCES usuario(id) ON DELETE RESTRICT,
  nome_propriedade TEXT, municipio TEXT, uf CHAR(2), referencia_local TEXT);
CREATE TABLE cultura(
  id SERIAL PRIMARY KEY, nome TEXT UNIQUE NOT NULL, categoria TEXT,
  unidade_padrao TEXT NOT NULL CHECK (unidade_padrao IN ('kg','un')),
  ciclo_medio_dias INT NOT NULL CHECK (ciclo_medio_dias > 0));
CREATE TABLE plantio(
  id SERIAL PRIMARY KEY,
  produtor_id INT NOT NULL REFERENCES produtor(usuario_id) ON DELETE RESTRICT,
  cultura_id INT NOT NULL REFERENCES cultura(id) ON DELETE RESTRICT,
  area_ha NUMERIC NOT NULL CHECK (area_ha > 0), data_plantio DATE NOT NULL,
  data_colheita_estimada DATE NOT NULL, volume_estimado NUMERIC NOT NULL CHECK (volume_estimado >= 0),
  status TEXT NOT NULL DEFAULT 'ativo' CHECK (status IN ('ativo','colhido','perdido')));
CREATE TABLE colheita(
  id SERIAL PRIMARY KEY, plantio_id INT NOT NULL REFERENCES plantio(id) ON DELETE RESTRICT,
  data_colheita DATE NOT NULL, volume_real NUMERIC NOT NULL CHECK (volume_real >= 0),
  unidade TEXT NOT NULL CHECK (unidade IN ('kg','un')));
CREATE TABLE oferta(
  id SERIAL PRIMARY KEY, colheita_id INT NOT NULL REFERENCES colheita(id) ON DELETE RESTRICT,
  produtor_id INT NOT NULL REFERENCES produtor(usuario_id) ON DELETE RESTRICT,
  preco_unitario NUMERIC NOT NULL CHECK (preco_unitario >= 0), unidade TEXT NOT NULL,
  quantidade_disponivel NUMERIC NOT NULL CHECK (quantidade_disponivel >= 0),
  local_retirada TEXT NOT NULL, ativa BOOLEAN NOT NULL DEFAULT true,
  publicada_em TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE reserva(
  id SERIAL PRIMARY KEY, oferta_id INT NOT NULL REFERENCES oferta(id) ON DELETE RESTRICT,
  comprador_id INT NOT NULL REFERENCES usuario(id) ON DELETE RESTRICT,
  quantidade NUMERIC NOT NULL CHECK (quantidade > 0),
  status reserva_status_t NOT NULL DEFAULT 'pendente',
  criada_em TIMESTAMPTZ NOT NULL DEFAULT now(), atualizada_em TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE VIEW vw_previsao_regional AS
SELECT c.nome AS cultura, date_trunc('month', p.data_colheita_estimada)::date AS mes,
       c.unidade_padrao AS unidade, SUM(p.volume_estimado) AS volume_total
FROM plantio p JOIN cultura c ON c.id = p.cultura_id
WHERE p.status = 'ativo' GROUP BY c.nome, mes, c.unidade_padrao;
CREATE INDEX ix_plantio_colheita ON plantio(data_colheita_estimada, cultura_id);
CREATE INDEX ix_plantio_produtor ON plantio(produtor_id);
CREATE INDEX ix_oferta_ativa ON oferta(ativa, publicada_em);
CREATE INDEX ix_reserva_comprador ON reserva(comprador_id, status);
-- Carga inicial: ciclos medios APROXIMADOS, a validar com EMATER/associacoes.
INSERT INTO cultura(nome,categoria,unidade_padrao,ciclo_medio_dias) VALUES
('Alface','hortalica','un',60),('Tomate','fruto','kg',110),('Couve','hortalica','un',70),
('Cenoura','raiz','kg',100),('Milho verde','grao','un',90),('Quiabo','fruto','kg',80),
('Mandioca','raiz','kg',300),('Banana','fruta','kg',365);
