from pathlib import Path

from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, RDFS, XSD
from pyshacl import validate

from src.database.connection import get_connection

NX = Namespace("https://example.org/nexusai/")

BASE_DIR = Path(__file__).resolve().parent


def build_graph() -> Graph:
    graph = Graph()
    graph.bind("nx", NX)

    graph.parse(
        str(BASE_DIR / "ontology.ttl"),
        format="turtle"
    )

    with get_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("SELECT * FROM departments")

            for row in cur.fetchall():
                node = NX[row["id"]]

                graph.add((node, RDF.type, NX.Department))
                graph.add((
                    node, RDFS.label,
                    Literal(row["name"])
                ))

            cur.execute("SELECT * FROM employees")

            for row in cur.fetchall():
                node = NX[row["id"]]

                graph.add((node, RDF.type, NX.Employee))
                graph.add((
                    node, RDFS.label,
                    Literal(row["name"])
                ))
                graph.add((
                    node, NX.employeeRole,
                    Literal(row["role"])
                ))

                if row["department_id"]:
                    graph.add((
                        node, NX.belongsTo,
                        NX[row["department_id"]]
                    ))

                if row["role"] == "manager":
                    graph.add((
                        node, RDF.type, NX.Manager
                    ))

            cur.execute("SELECT * FROM projects")

            for row in cur.fetchall():
                node = NX[row["id"]]

                graph.add((node, RDF.type, NX.Project))
                graph.add((
                    node, RDFS.label,
                    Literal(row["name"])
                ))

                if row["department_id"]:
                    graph.add((
                        node, NX.ownedBy,
                        NX[row["department_id"]]
                    ))

                graph.add((
                    node, NX.projectPriority,
                    Literal(row["priority"])
                ))
                graph.add((
                    node, NX.projectStatus,
                    Literal(row["status"])
                ))

            cur.execute("SELECT * FROM assets")

            for row in cur.fetchall():
                node = NX[row["id"]]

                graph.add((node, RDF.type, NX.Asset))
                graph.add((
                    node, RDFS.label,
                    Literal(row["name"])
                ))
                graph.add((
                    node, NX.assetCategory,
                    Literal(row["category"])
                ))
                graph.add((
                    node, NX.assetStatus,
                    Literal(row["status"])
                ))
                graph.add((
                    node, NX.assetCost,
                    Literal(
                        row["cost"],
                        datatype=XSD.decimal
                    )
                ))

    return graph


def validate_graph(graph: Graph) -> tuple[bool, str]:
    conforms, _, report = validate(
        data_graph=graph,
        shacl_graph=str(BASE_DIR / "shapes.ttl"),
        inference="rdfs"
    )

    return bool(conforms), str(report)


if __name__ == "__main__":
    graph = build_graph()

    valid, report = validate_graph(graph)

    print("Total RDF triples:", len(graph))
    print("SHACL validation:", valid)
    print(report)

    if not valid:
        raise SystemExit(1)

    output = Path("data/processed/enterprise_graph.ttl")
    output.parent.mkdir(parents=True, exist_ok=True)

    graph.serialize(
        destination=str(output),
        format="turtle"
    )

    print("Knowledge graph saved:", output)
