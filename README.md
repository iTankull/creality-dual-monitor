# Creality Dual Monitor

Aplicativo local para acompanhar simultaneamente as câmeras da Creality Ender 3 V3 KE e K1C no Windows.

## Versão 6

- Painel web local com as duas câmeras lado a lado.
- Aplicativo na bandeja do Windows, com inicialização automática.
- Atualização iniciada pelo painel ou pelo menu da bandeja.
- Consulta de Releases públicas do GitHub.
- Verificação SHA-256 do pacote baixado.
- Substituição dos executáveis com backup e recuperação em caso de falha.

## Instalação da primeira versão com atualizador

A instalação v5 não contém o atualizador. Para migrar para v6 pela primeira vez, publique a primeira Release e use o instalador incluído nela:

1. Abra **Actions** neste repositório.
2. Selecione **Build and publish Windows release** e clique em **Run workflow**.
3. Informe a versão `v6.0.0`.
4. Quando o workflow terminar, abra **Releases** e baixe `CrealityDualMonitor-Windows.zip`.
5. Extraia o ZIP e execute `INSTALAR-V6.bat`.

Depois dessa migração inicial, as próximas versões poderão ser instaladas pelo botão **Verificar atualizações** do painel.

## Publicar uma versão nova

Execute o workflow **Build and publish Windows release** e informe a próxima versão (por exemplo, `v6.0.1`). O workflow compila os dois executáveis, cria o pacote Windows, calcula o SHA-256 e publica uma GitHub Release.

Também é possível publicar por uma tag Git `vX.Y.Z`.

## Desenvolvimento local

Em Windows 10/11 com Python 3, execute `COMPILAR-E-INSTALAR.bat`. O processo compila o aplicativo e o atualizador usando PyInstaller.

Leia `LEIA-ME.txt` para mais detalhes.
