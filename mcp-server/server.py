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
        args = msg["params"]["arguments"]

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



for i in sys.stdin:
    msg = json.loads(i)
    print(i, file=sys.stderr)

    reply = handle(msg)

    if reply is not None:
        send(reply)