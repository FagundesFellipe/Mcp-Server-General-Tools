"""Caso de uso de consulta de uma fatura fictícia."""

from mcp_hub.observability import observar_componente
from mcp_hub.tools.invoices.application.ports import (
    FalhaTecnicaRepositorioFaturas,
    RepositorioFaturas,
)
from mcp_hub.tools.invoices.contracts.internal import ConsultarFatura, FaturaInterna


class FaturaNaoEncontrada(Exception):
    """Indica que não há uma fatura para o identificador público consultado."""


class FalhaConsultaFatura(Exception):
    """Indica que a consulta não pôde ser concluída por uma falha técnica."""


class ConsultarFaturaUseCase:
    """Executa uma consulta de fatura sem depender da fonte de dados."""

    def __init__(self, repositorio: RepositorioFaturas) -> None:
        """Recebe a porta de leitura usada para localizar a fatura."""
        self._repositorio = repositorio

    def executar(self, comando: ConsultarFatura) -> FaturaInterna:
        """Consulta a fatura e distingue ausência de uma falha técnica."""
        with observar_componente("caso_de_uso.consultar_fatura"):
            try:
                fatura = self._repositorio.buscar_por_id_publico(
                    comando.fatura_id_publico
                )
            except FalhaTecnicaRepositorioFaturas as error:
                raise FalhaConsultaFatura from error

            if fatura is None:
                raise FaturaNaoEncontrada
            return fatura
