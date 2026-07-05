import sys
from antlr4 import *

from SolveSelLexer import SolveSelLexer
from SolveSelParser import SolveSelParser
from SolveSelVisitor import SolveSelVisitor

def resolver_sistema_cramer(matriz_A, vector_B, variables):
    def calcular_determinante_2x2(m):
        return m[0][0] * m[1][1] - m[0][1] * m[1][0]

    if len(matriz_A) != 2 or len(matriz_A[0]) != 2:
        return None, "Dimensiones de matriz no optimizadas para Cramer 2x2 nativo en este bloque."

    det_principal = calcular_determinante_2x2(matriz_A)
    if abs(det_principal) < 1e-9:
        return None, "Sistema Incompatible o Indeterminado (Determinante = 0)."

    resultados = {}
    m_x = [[vector_B[0], matriz_A[0][1]], [vector_B[1], matriz_A[1][1]]]
    m_y = [[matriz_A[0][0], vector_B[0]], [matriz_A[1][0], vector_B[1]]]

    resultados[variables[0]] = calcular_determinante_2x2(m_x) / det_principal
    resultados[variables[1]] = calcular_determinante_2x2(m_y) / det_principal

    return resultados, "Éxito"


class AgenteExtractor:
    def __init__(self, nombre):
        self.nombre = nombre

    def procesar_termino(self, tipo, contenido):
        return f'    printf("Extraido: {contenido} ({tipo})\\n");'


class AgenteValidador:
    def __init__(self, nombre):
        self.nombre = nombre

    def validar_sistema(self, nombre_sistema, num_ecuaciones, num_variables):
        lineas = []
        lineas.append(f'    printf("Analizando consistencia de {nombre_sistema}\\n");')
        lineas.append(f'    printf("{num_ecuaciones} ecuaciones con {num_variables} incognitas detectadas.\\n");')
        if num_ecuaciones != num_variables:
            lineas.append(f'    printf("[ERROR] Sistema no balanceado dimensionalmente.\\n");')
        return lineas


class AgenteResolutor:
    def __init__(self, nombre):
        self.nombre = nombre

    def ejecutar_resolucion_real(self, matriz_A, vector_B, variables, nombre_sistema):
        lineas = []
        lineas.append(f'    printf("Generando espacio de matriz para {nombre_sistema}\\n");')
        
        soluciones, estado = resolver_sistema_cramer(matriz_A, vector_B, variables)
        
        if soluciones:
            lista_prints = []
            for var in variables:
                val = soluciones[var]
                lista_prints.append(f"{var} = {val:.2f}")
            resultado_str = " | ".join(lista_prints)
            lineas.append(f'    printf("Resultado final calculado: {resultado_str}\\n\\n");')
        else:
            lineas.append(f'    printf("[ERROR MATEMATICO] {estado}\\n\\n");')
            
        return lineas


class MultiAgenteVisitor(SolveSelVisitor):
    def __init__(self):
        self.reporte_agentes_c = []
        
        self.variables_actuales = set()
        self.ecuaciones_actuales = []
        self.coeficientes_ecuacion_de_turno = {}
        self.independiente_de_turno = 0.0
        
        self.matriz_A_sistema = []
        self.vector_B_sistema = []
        
        self.signo_actual = 1.0

        self.ag_extractor = AgenteExtractor("Agente_Extractor_Variables")
        self.ag_validador = AgenteValidador("Agente_Validador_Semantico")
        self.ag_resolutor = AgenteResolutor("Agente_Resolutor_Matricial")

    def visitEcuacion(self, ctx):
        izq = ctx.expr(0).getText()
        der = ctx.expr(1).getText()
        self.ecuaciones_actuales.append(f"{izq} = {der}")
        self.reporte_agentes_c.append(f'    printf("Ecuacion leida: {izq} = {der}\\n");')
        
        self.coeficientes_ecuacion_de_turno = {}
        self.signo_actual = 1.0
        self.visit(ctx.expr(0))
        
        try:
            self.independiente_de_turno = float(der)
        except ValueError:
            self.independiente_de_turno = 0.0
            
        self.matriz_A_sistema.append(self.coeficientes_ecuacion_de_turno)
        self.vector_B_sistema.append(self.independiente_de_turno)
        return None

    def visitAddSub(self, ctx):
        self.visit(ctx.expr(0))
        
        antiguo_signo = self.signo_actual
        if ctx.op.text == '-':
            self.signo_actual = -1.0
        else:
            self.signo_actual = 1.0
            
        self.visit(ctx.expr(1))
        
        self.signo_actual = antiguo_signo
        return None

    def visitCoeffVar(self, ctx):
        var = ctx.ID().getText()
        coef = ctx.NUMBER().getText()
        self.variables_actuales.add(var)
        
        valor_coef = float(coef) * self.signo_actual
        self.coeficientes_ecuacion_de_turno[var] = valor_coef
        
        cmd_c = self.ag_extractor.procesar_termino("Monomio Mixto", f"Coeficiente {valor_coef} con Variable {var}")
        self.reporte_agentes_c.append(cmd_c)
        return None

    def visitSoloVar(self, ctx):
        var = ctx.ID().getText()
        self.variables_actuales.add(var)
        
        valor_coef = 1.0 * self.signo_actual
        self.coeficientes_ecuacion_de_turno[var] = valor_coef
        
        cmd_c = self.ag_extractor.procesar_termino("Variable Sola", f"Variable {var} con Coeficiente {valor_coef}")
        self.reporte_agentes_c.append(cmd_c)
        return None

    def visitResolver(self, ctx):
        nombre_sistema = ctx.ID().getText()
        vars_list = sorted(list(self.variables_actuales))
        eqs_list = list(self.ecuaciones_actuales)

        self.reporte_agentes_c.append(f'    printf("\\n>> INICIANDO ENTORNO PARA: {nombre_sistema} <<\\n");')

        lineas_val = self.ag_validador.validar_sistema(nombre_sistema, len(eqs_list), len(vars_list))
        self.reporte_agentes_c.extend(lineas_val)

        matriz_numerica_A = []
        for eq_dict in self.matriz_A_sistema:
            fila = []
            for v in vars_list:
                fila.append(eq_dict.get(v, 0.0))
            matriz_numerica_A.append(fila)

        lineas_res = self.ag_resolutor.ejecutar_resolucion_real(matriz_numerica_A, self.vector_B_sistema, vars_list, nombre_sistema)
        self.reporte_agentes_c.extend(lineas_res)

        self.reporte_agentes_c.append('    printf("----------------------------------------------------------------------\\n\\n");')

        self.variables_actuales = set()
        self.ecuaciones_actuales = []
        self.matriz_A_sistema = []
        self.vector_B_sistema = []

    def generar_codigo_c(self):
        codigo = []
        codigo.append("#include <stdio.h>\n")
        codigo.append("void resolver_sistema_sel() {")
        for linea in self.reporte_agentes_c:
            codigo.append(linea)
        codigo.append("}")
        return "\n".join(codigo)


if __name__ == "__main__":
    input_code = """
    2x + 3y = 13;
    1x + 1y = 5;
    solve(sistema_XY);

    2b + 5a = 20;
    4b + 1a = 12;
    solve(sistema_AB);

    1m + 1n = 8;
    1m - 1n = 2;
    solve(sistema_MN);

    3p + 2q = 14;
    1p + 4q = 18;
    solve(sistema_PQ);

    1r + 1s = 5;
    2r + 1s = 8;
    1r - 1s = 1;
    solve(sistema_RS);

    1u + 1v = 6;
    2u + 2v = 12;
    solve(sistema_UV);
    """
    
    lexer = SolveSelLexer(InputStream(input_code))
    stream = CommonTokenStream(lexer)
    parser = SolveSelParser(stream)
    tree = parser.root()
    
    if parser.getNumberOfSyntaxErrors() == 0:
        try:
            visitor = MultiAgenteVisitor()
            visitor.visit(tree)
            with open("solve_sel_bridge.c", "w", encoding="utf-8") as f:
                f.write(visitor.generar_codigo_c())
                f.flush()
        except Exception as e:
            pass