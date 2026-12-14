import os
import sys
import json
from pathlib import Path

path = Path(__file__).parent / "lectures.json"

with path.open() as file:
    lectures = json.load(file)

tools = [
    {
        "name" : "find_lecture",
        "description" : "Retrieve lecture information by lecture number",
        "inputSchema": {
            "type": "object",
            "properties": {
                "number": {
                    "type": "integer",
                    "description": "Lecture number from 1 to 10"
                }
            },
            "required": ["number"]
        }
    },

    {
        "name" : "search_lectures",
        "description" : "Retrieve lecture information by lecture topic or/and title",
        "inputSchema" : {
            "type" : "object",
            "properties" : {
                "query" : {
                    "type" : "string",
                    "description" : "Lecture titles and topics from first till the last."
                }
            },
            "required" : ["query"]
        }
    }
]

# Keep the lecture protocol usable without importing the web dependencies.
sys.path.insert(0, str(path.resolve().parents[1]))
project_tools = {
    "list_groups": "Discover available study groups and their numeric identifiers.",
    "join_group": "Join a study group using its numeric group_id.",
    "list_sessions": "List scheduled sessions for a study group you belong to.",
}
for name, description in project_tools.items():
    properties = {} if name == "list_groups" else {"group_id": {"type": "integer", "minimum": 1, "maximum": 2147483647}}
    tools.append({"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties, "required": list(properties),
        "additionalProperties": False,
    }})


def project_call(name, args):
    from app.services.groups import GroupError
    from app.services.students import AuthenticationRequired
    from app.services.tools import call

    try:
        group_id = args.get("group_id") if isinstance(args, dict) else None
        if name == "list_groups":
            if args != {}:
                raise ValueError
        elif type(group_id) is not int or not 1 <= group_id <= 2147483647 or len(args) != 1:
            raise ValueError
        data = call(name, os.getenv("MCP_TOKEN"), group_id)
        return {"content": [{"type": "text", "text": json.dumps(data)}], "isError": False}
    except ValueError:
        message = "Invalid tool arguments."
    except AuthenticationRequired:
        message = "Sign in with a valid MCP_TOKEN."
    except GroupError as exc:
        message = str(exc)
    except Exception:
        message = "Study Groups is unavailable."
    return {"content": [{"type": "text", "text": message}], "isError": True}


def handle(msg):
    method = msg.get("method")

    if method == "initialize":
        reply = {
            "jsonrpc" : "2.0",
            "id" : msg["id"],
            "result" : {
                "protocolVersion": "2025-11-25",
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "lectures",
                    "version": "0.1.0"
                }
            }
        }

        return reply


    elif method == "tools/list":
        return {
            "jsonrpc" : "2.0",
            "id" : msg["id"],
            "result" : {
                "tools" : tools
            }
        }

    elif method == "notifications/initialized":
        return None

    elif method == "tools/call":
        name = msg["params"]["name"]
        args = msg["params"].get("arguments", {})
        if name in project_tools:
            return {"jsonrpc": "2.0", "id": msg["id"], "result": project_call(name, args)}

        if name == "find_lecture":
            number = args["number"]

            for lecture in lectures:
                if lecture["number"] == number:
                    text = (
                        f"Lecture {lecture['number']}: "
                        f"{lecture['title']}. "
                        f"Topics: {lecture['topics']}"
                    )

                    return {
                        "jsonrpc": "2.0",
                        "id": msg["id"],
                        "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": text
                            }
                        ],
                        "isError": False
                        }
                    }

            return {
                "jsonrpc": "2.0",
                "id": msg["id"],
                "result": {
                "content": [
                    {
                        "type": "text",
                        "text": f"Lecture {number} not found"
                    }
                ],
                "isError": True
                }
            }

        elif name == "search_lectures":
            matches = []
            query = args["query"].lower()


            for lecture in lectures:
                text = (
                    f"Lecture {lecture['number']}: "
                    f"{lecture['title']}. "
                    f"Topics: {lecture['topics']}"
                )
                if query in lecture["title"].lower() or query in lecture["topics"].lower():
                    matches.append(text)

            text = "\n".join(matches) if matches else "No matching lectures found."

            return {
                    "jsonrpc": "2.0",
                    "id": msg["id"],
                    "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": text
                        }
                    ],
                    "isError": False
                    }
                }

        else: return {
            "jsonrpc": "2.0",
            "id": msg["id"],
            "error": {
                "code": -32602,
                "message": "Unknown tool"
            }
        }


    else: return {
    "jsonrpc": "2.0",
    "id": msg["id"],
    "error": {
        "code": -32601,
        "message": "Unknown method"
    }
}

def send(reply):
    print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    for line in sys.stdin:
        reply = handle(json.loads(line))
        if reply is not None:
            send(reply)
