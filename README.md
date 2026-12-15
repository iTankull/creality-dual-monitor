# Creality Dual Monitor

Aplicativo local para acompanhar simultaneamente as câmeras e a telemetria da Creality Ender 3 V3 KE e K1C no Windows.

## Versão 7.0.0

- Mantém as duas câmeras lado a lado com proxy local.
- Monitora temperaturas do bico e da mesa.
- Exibe status, nome do arquivo, progresso e tempos reportados pelo firmware.
- Indica conexão individual de cada impressora.
- Mostra um comparativo das duas máquinas.
- Envia notificações do Windows para conclusão, falha, cancelamento e perda de conexão.
- Mantém o ícone na bandeja e o atualizador do GitHub.

## Compatibilidade e comunicação

O firmware original Creality OS utiliza uma conexão WebSocket local na porta 9999 para telemetria. A implementação usa esse canal e não exige root nem conta Creality Cloud. O protocolo é não documentado formalmente e pode variar entre versões de firmware; valide os campos recebidos na sua rede antes de confiar nos valores.

O tempo restante é exibido somente quando reportado pela impressora. O aplicativo não calcula ETA a partir da porcentagem de progresso.

## Publicar a v7

1. Abra **Actions** neste repositório.
2. Execute **Build and publish Windows release**.
3. Informe a versão `v7.0.0`.
4. Aguarde a compilação e abra **Releases**.
5. O aplicativo v6 instalado detectará a v7 pelo botão **Verificar atualizações**.

O atualizador existente foi preservado. A v7 substitui apenas os executáveis do aplicativo e do atualizador conforme o pacote publicado.

## Desenvolvimento local

Em Windows 10/11 com Python 3, execute `COMPILAR-E-INSTALAR.bat`. Dependências estão em `requirements-build.txt`.
