from rdflib import Graph

from src.knowledge_graph.builder import NX, build_graph


def get_department_managers(
    employee_id: str,
    graph: Graph | None = None
) -> list[dict]:

    if graph is None:
        graph = build_graph()

    query = """
    PREFIX nx: <https://example.org/nexusai/>
    PREFIX rdfs:
        <http://www.w3.org/2000/01/rdf-schema#>

    SELECT DISTINCT ?manager ?name ?departmentName
    WHERE {
        ?employee nx:belongsTo ?department .

        ?department rdfs:label ?departmentName .

        ?manager a nx:Manager ;
            nx:belongsTo ?department ;
            rdfs:label ?name .

        FILTER (?manager != ?employee)
    }
    ORDER BY ?manager
    """

    rows = graph.query(
        query,
        initBindings={
            "employee": NX[employee_id]
        }
    )

    return [
        {
            "manager_id": str(row.manager).split("/")[-1],
            "name": str(row.name),
            "department": str(row.departmentName)
        }
        for row in rows
    ]


def get_department_projects(
    employee_id: str,
    graph: Graph | None = None
) -> list[dict]:

    if graph is None:
        graph = build_graph()

    query = """
    PREFIX nx: <https://example.org/nexusai/>
    PREFIX rdfs:
        <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?project ?name ?priority
    WHERE {
        ?employee nx:belongsTo ?department .

        ?project a nx:Project ;
            nx:ownedBy ?department ;
            nx:projectStatus "active" ;
            nx:projectPriority ?priority ;
            rdfs:label ?name .
    }
    ORDER BY ?project
    """

    rows = graph.query(
        query,
        initBindings={
            "employee": NX[employee_id]
        }
    )

    return [
        {
            "project_id": str(row.project).split("/")[-1],
            "name": str(row.name),
            "priority": str(row.priority)
        }
        for row in rows
    ]


def get_available_gpus(
    graph: Graph | None = None
) -> list[dict]:

    if graph is None:
        graph = build_graph()

    query = """
    PREFIX nx: <https://example.org/nexusai/>
    PREFIX rdfs:
        <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?asset ?name ?cost
    WHERE {
        ?asset a nx:Asset ;
            nx:assetCategory "GPU" ;
            nx:assetStatus "available" ;
            nx:assetCost ?cost ;
            rdfs:label ?name .
    }
    ORDER BY ?cost
    """

    return [
        {
            "asset_id": str(row.asset).split("/")[-1],
            "name": str(row.name),
            "cost": str(row.cost)
        }
        for row in graph.query(query)
    ]
