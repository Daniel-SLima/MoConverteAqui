# MoOrganizaAqui — Especificação de design

## Objetivo

Criar um aplicativo desktop para Windows, distribuído como executável, que ajude usuários não técnicos a organizar, converter e reduzir arquivos de imagem e PDF. O aplicativo funciona localmente e não altera os arquivos originais.

## Público e princípios

O foco é uma pessoa organizando documentos. A experiência deve ser direta, visualmente limpa e segura:

- interface clara, com fundo branco e tons de roxo, sem recursos de conta ou login;
- fluxo guiado: adicionar arquivos, escolher ação, configurar, escolher saída e processar;
- operação offline, sem envio de documentos à internet;
- resultados em novos arquivos, preservando os originais;
- controles avançados disponíveis, mas um perfil recomendado selecionado por padrão.

## Interface

A tela inicial terá cartões com ações:

1. Comprimir imagem;
2. Comprimir PDF;
3. Imagem para PDF;
4. Juntar PDFs;
5. Dividir PDF;
6. PDF para imagens.

Cada operação terá uma fila própria. Arquivos podem ser adicionados por botão ou por arrastar e soltar. Quando a operação exigir ordem (criar PDF com imagens ou juntar PDFs), a fila permitirá reordenar itens e páginas relevantes antes da geração.

Ao final, será exibido um resumo de resultados, com acesso à pasta de saída, tamanhos antes/depois e percentual economizado. O histórico local permitirá encontrar resultados recentes e abrir sua pasta.

## Funcionalidades da primeira versão

### Imagens

- Comprimir JPG, PNG e WebP.
- Redimensionar imagens.
- Converter entre JPG, PNG e WebP quando compatível.
- Corrigir automaticamente a orientação baseada nos metadados EXIF.
- Criar PDF de uma ou várias imagens, com reordenação.
- Selecionar perfil: Recomendado, Menor arquivo ou Melhor qualidade.
- Permitir qualidade e dimensões manuais sem bloquear escolhas potencialmente degradantes; exibir aviso informativo quando textos ou detalhes possam perder legibilidade.

### PDFs

- Comprimir e manter o resultado em PDF.
- Juntar PDFs e reorganizar seus itens antes de salvar.
- Dividir por páginas específicas, intervalos ou uma página por arquivo.
- Extrair páginas selecionadas em outro PDF.
- Girar páginas.
- Converter páginas em imagens.

### Processamento em lote

- Processar vários arquivos com uma operação compatível de cada vez.
- Mostrar progresso individual.
- Continuar com os demais arquivos quando um item falhar.
- Criar nomes de saída sem sobrescrever arquivos existentes.
- Usar uma pasta padrão `MoOrganizaAqui - Resultados`, configurável pelo usuário.

### Conveniências

- Prévia de tamanho original, estimativa/resultado final e percentual economizado.
- Histórico recente pesquisável.
- Botão “Refazer com outra qualidade” após uma compressão.
- Detecção clara de arquivos corrompidos, protegidos por senha, incompatíveis ou sem permissão de leitura/gravação.

## Arquitetura proposta

- Interface gráfica Python com tema claro branco e roxo.
- Serviço de fila em segundo plano, mantendo a interface responsiva.
- Módulo de imagens responsável por leitura, orientação, conversão, redimensionamento e compressão.
- Módulo de PDFs responsável por compressão, combinação, separação, extração, rotação e renderização de páginas.
- Módulo de arquivos responsável por validação, nomes seguros, pasta de saída e relatórios de execução.
- Persistência local mínima para preferências e histórico; nunca guardar ou transmitir o conteúdo dos documentos.
- Empacotamento para Windows como executável ou instalador, com dependências necessárias incluídas.

## Fluxo de dados

1. Usuário seleciona uma ação na tela inicial.
2. Adiciona arquivos à fila e, quando aplicável, ajusta a ordem.
3. Escolhe perfil recomendado ou configura parâmetros manuais.
4. Define a pasta de saída.
5. A fila processa cada arquivo em segundo plano e registra sucesso ou erro por item.
6. O aplicativo apresenta um resumo e permite abrir os resultados ou refazer uma compressão com qualidade diferente.

## Segurança e tratamento de erros

- Nunca substituir o arquivo original.
- Validar formatos, legibilidade e permissões antes do processamento quando possível.
- Detectar PDFs protegidos por senha e informar o usuário, sem tentar burlar a proteção.
- Não parar o lote inteiro por falha de um único arquivo.
- Mostrar mensagem clara e acionável para cada erro.

## Qualidade e testes

- Testes automatizados para conversões, compressões, separação e combinação de PDF, orientação EXIF e preservação dos originais.
- Testes manuais com lotes de imagens, PDFs escaneados, PDFs digitais, arquivos grandes e nomes com acentos.
- Validação visual de arquivos gerados e verificação de que abrem normalmente no Windows.

## Fora do escopo inicial

- Processar diferentes operações encadeadas dentro de uma única fila.
- Tema escuro.
- Serviços em nuvem, sincronização ou compartilhamento online.
- Contornar proteção por senha ou DRM.
