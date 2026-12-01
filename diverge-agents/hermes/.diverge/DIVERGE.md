---
{
  "type": "agent",
  "name": "hermes",
  "description": "An agent that runs a Hermes gateway.",
  "schema": {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "Agent",
    "description": "An agent running against Hermes (Nous Research's agent harness).\n\nEvery field here is HONORABLE: it names a mechanism the container\nactually has — a `config.yaml` key its harness writes before\nHermes starts, or a per-request field on the run it drives — and\nnothing else made the cut. What Hermes cannot be told through its\nwire is not here: no skill preloading (skills arrive as mounts\nunder `/root/.hermes/external-skills/`, one directory per skill\nholding its `SKILL.md`, and Hermes indexes them itself — that\npath, not its own `skills/`, which it writes into), no\ntemperature (Hermes has no\nmain-agent sampling key), no thinking-token budget (the\n[`effort`](Self::effort) ladder is the whole reasoning\nvocabulary).\n\n# Credentials\n\nEvery credential is a field: the provider's is a member of the\nprovider, and a toolset's a member of the toolset, each required\nexactly where what it authenticates is chosen. A credential is\nread from the arguments once, when the agent registers, and held\nfor the container's life; a login that refreshes is kept, as it\nrefreshes, in the program's own database. No error carries a\ncredential's value.",
    "type": "object",
    "properties": {
      "provider": {
        "description": "The inference source — Hermes is multi-provider by design,\nthis picks which, and carries the credential its auth\nneeds. See [`Provider`].",
        "$ref": "#/$defs/Provider"
      },
      "model": {
        "description": "The model to run, in the provider's own naming.",
        "type": "string"
      },
      "system_prompt": {
        "description": "The system prompt, applied per request.",
        "type": [
          "string",
          "null"
        ]
      },
      "effort": {
        "description": "Reasoning effort. Absent = the provider's own default;\n[`none`](Effort::None) = explicitly disabled — Hermes's own\ndisable sentinel, which is why absence and `none` are\ndifferent facts. See [`Effort`].",
        "anyOf": [
          {
            "$ref": "#/$defs/Effort"
          },
          {
            "type": "null"
          }
        ]
      },
      "toolsets": {
        "description": "Hermes's LOCAL capabilities, one switch each: an\n`Option<bool>` where a tool takes nothing, that tool's own\nargument structure where it takes\nanything — absent is off either way, and the whole structure\nabsent is everything off. (The caller's MCP tools ride beside\nthese regardless, and the tool containers the agent asks for\nare [`dependencies`](Self::dependencies).) See [`Toolsets`].",
        "$ref": "#/$defs/Toolsets",
        "default": {}
      },
      "dependencies": {
        "description": "The tool containers this agent depends on, each a dependency\ntool template the caller deploys and serves to it as an MCP\nserver, exactly as the SDK's [`Template`] states one: that\ntype's JSON Schema is what `--schema` prints for this member,\nin `/.diverge/DIVERGE.md`, and this list, unchanged, is what the\nregistration answers — one schema, from the one type, at both.\nAbsent is none.",
        "type": "array",
        "items": {
          "$ref": "#/$defs/Template"
        }
      }
    },
    "required": [
      "provider",
      "model"
    ],
    "$defs": {
      "Provider": {
        "description": "The inference source.\n\nUntagged, discriminated by each variant's own `provider` constant\n— the same discipline the [`Agent`](super::super::super::Agent)\nunion uses for `upstream`. One variant per provider because the\nargument sets genuinely differ: most are the discriminator and\none `api_key`, but bedrock names its auth shape (which fixes its\nmembers), vertex its document, project and region, azure-foundry\nand custom carry their endpoints — and each credential applies\nthrough a mechanism the variant's own docs spell out.\n\nCLOSED at the pin, deliberately: user plugins can extend Hermes's\nregistry, but the container runs stock Hermes, so the bundled set\nis the whole vocabulary — minus `copilot-acp`, whose auth is not\nHermes's to hold (see [the module](super)). The OAuth providers\ntake a login that refreshes; the module doc says what that means.\n\nHermes's own `auto` — provider detection from whatever\ncredentials happen to be present — is deliberately NOT here, and\nit is not even coherent: the arguments carry exactly one\nprovider's credential, so there is nothing to detect.",
        "anyOf": [
          {
            "description": "See [`actual::Provider`](super::actual::Provider).",
            "$ref": "#/$defs/Provider2"
          },
          {
            "description": "See [`ai_gateway::Provider`](super::ai_gateway::Provider).",
            "$ref": "#/$defs/Provider3"
          },
          {
            "description": "See [`alibaba::Provider`](super::alibaba::Provider).",
            "$ref": "#/$defs/Provider4"
          },
          {
            "description": "See [`alibaba_coding_plan::Provider`](super::alibaba_coding_plan::Provider).",
            "$ref": "#/$defs/Provider5"
          },
          {
            "description": "See [`anthropic::Provider`](super::anthropic::Provider).",
            "$ref": "#/$defs/Provider6"
          },
          {
            "description": "See [`arcee::Provider`](super::arcee::Provider).",
            "$ref": "#/$defs/Provider7"
          },
          {
            "description": "See [`azure_foundry::Provider`](super::azure_foundry::Provider).",
            "$ref": "#/$defs/Provider8"
          },
          {
            "description": "See [`bedrock::Provider`](super::bedrock::Provider).",
            "$ref": "#/$defs/Provider9"
          },
          {
            "description": "See [`commandcode::Provider`](super::commandcode::Provider).",
            "$ref": "#/$defs/Provider10"
          },
          {
            "description": "See [`commandcode_anthropic::Provider`](super::commandcode_anthropic::Provider).",
            "$ref": "#/$defs/Provider11"
          },
          {
            "description": "See [`copilot::Provider`](super::copilot::Provider).",
            "$ref": "#/$defs/Provider12"
          },
          {
            "description": "See [`custom::Provider`](super::custom::Provider).",
            "$ref": "#/$defs/Provider13"
          },
          {
            "description": "See [`deepinfra::Provider`](super::deepinfra::Provider).",
            "$ref": "#/$defs/Provider14"
          },
          {
            "description": "See [`deepseek::Provider`](super::deepseek::Provider).",
            "$ref": "#/$defs/Provider15"
          },
          {
            "description": "See [`fireworks::Provider`](super::fireworks::Provider).",
            "$ref": "#/$defs/Provider16"
          },
          {
            "description": "See [`gemini::Provider`](super::gemini::Provider).",
            "$ref": "#/$defs/Provider17"
          },
          {
            "description": "See [`gmi::Provider`](super::gmi::Provider).",
            "$ref": "#/$defs/Provider18"
          },
          {
            "description": "See [`huggingface::Provider`](super::huggingface::Provider).",
            "$ref": "#/$defs/Provider19"
          },
          {
            "description": "See [`kilocode::Provider`](super::kilocode::Provider).",
            "$ref": "#/$defs/Provider20"
          },
          {
            "description": "See [`kimi_coding::Provider`](super::kimi_coding::Provider).",
            "$ref": "#/$defs/Provider21"
          },
          {
            "description": "See [`kimi_coding_cn::Provider`](super::kimi_coding_cn::Provider).",
            "$ref": "#/$defs/Provider22"
          },
          {
            "description": "See [`meta_ai::Provider`](super::meta_ai::Provider).",
            "$ref": "#/$defs/Provider23"
          },
          {
            "description": "See [`minimax::Provider`](super::minimax::Provider).",
            "$ref": "#/$defs/Provider24"
          },
          {
            "description": "See [`minimax_cn::Provider`](super::minimax_cn::Provider).",
            "$ref": "#/$defs/Provider25"
          },
          {
            "description": "See [`minimax_oauth::Provider`](super::minimax_oauth::Provider).",
            "$ref": "#/$defs/Provider26"
          },
          {
            "description": "See [`nebius_token_factory::Provider`](super::nebius_token_factory::Provider).",
            "$ref": "#/$defs/Provider27"
          },
          {
            "description": "See [`nous::Provider`](super::nous::Provider).",
            "$ref": "#/$defs/Provider28"
          },
          {
            "description": "See [`novita::Provider`](super::novita::Provider).",
            "$ref": "#/$defs/Provider29"
          },
          {
            "description": "See [`nvidia::Provider`](super::nvidia::Provider).",
            "$ref": "#/$defs/Provider30"
          },
          {
            "description": "See [`ollama_cloud::Provider`](super::ollama_cloud::Provider).",
            "$ref": "#/$defs/Provider31"
          },
          {
            "description": "See [`openai_codex::Provider`](super::openai_codex::Provider).",
            "$ref": "#/$defs/Provider32"
          },
          {
            "description": "See [`opencode_free::Provider`](super::opencode_free::Provider).",
            "$ref": "#/$defs/Provider33"
          },
          {
            "description": "See [`opencode_go::Provider`](super::opencode_go::Provider).",
            "$ref": "#/$defs/Provider34"
          },
          {
            "description": "See [`opencode_zen::Provider`](super::opencode_zen::Provider).",
            "$ref": "#/$defs/Provider35"
          },
          {
            "description": "See [`openrouter::Provider`](super::openrouter::Provider).",
            "$ref": "#/$defs/Provider36"
          },
          {
            "description": "See [`qwen_oauth::Provider`](super::qwen_oauth::Provider).",
            "$ref": "#/$defs/Provider37"
          },
          {
            "description": "See [`router::Provider`](super::router::Provider).",
            "$ref": "#/$defs/Provider38"
          },
          {
            "description": "See [`stepfun::Provider`](super::stepfun::Provider).",
            "$ref": "#/$defs/Provider39"
          },
          {
            "description": "See [`upstage::Provider`](super::upstage::Provider).",
            "$ref": "#/$defs/Provider40"
          },
          {
            "description": "See [`vertex::Provider`](super::vertex::Provider).",
            "$ref": "#/$defs/Provider41"
          },
          {
            "description": "See [`xai::Provider`](super::xai::Provider).",
            "$ref": "#/$defs/Provider42"
          },
          {
            "description": "See [`xiaomi::Provider`](super::xiaomi::Provider).",
            "$ref": "#/$defs/Provider43"
          },
          {
            "description": "See [`zai::Provider`](super::zai::Provider).",
            "$ref": "#/$defs/Provider44"
          }
        ]
      },
      "Provider2": {
        "description": "Actual Computer.\n\nAPPLICATION: the harness sets `ACTUAL_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `actual`.",
            "$ref": "#/$defs/Actual"
          },
          "api_key": {
            "description": "The API key, applied as `ACTUAL_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Actual": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "actual"
        ]
      },
      "Provider3": {
        "description": "Vercel AI Gateway.\n\nAPPLICATION: the harness sets `AI_GATEWAY_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `ai-gateway`.",
            "$ref": "#/$defs/AiGateway"
          },
          "api_key": {
            "description": "The API key, applied as `AI_GATEWAY_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "AiGateway": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "ai-gateway"
        ]
      },
      "Provider4": {
        "description": "Alibaba Cloud (DashScope).\n\nAPPLICATION: the harness sets `DASHSCOPE_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `alibaba`.",
            "$ref": "#/$defs/Alibaba"
          },
          "api_key": {
            "description": "The API key, applied as `DASHSCOPE_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Alibaba": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "alibaba"
        ]
      },
      "Provider5": {
        "description": "Alibaba Cloud's dedicated coding tier.\n\nAPPLICATION: the harness sets `ALIBABA_CODING_PLAN_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.\n(`DASHSCOPE_API_KEY` is an accepted fallback in Hermes; the\nspecific var is the one set.)",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `alibaba-coding-plan`.",
            "$ref": "#/$defs/AlibabaCodingPlan"
          },
          "api_key": {
            "description": "The API key, applied as `ALIBABA_CODING_PLAN_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "AlibabaCodingPlan": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "alibaba-coding-plan"
        ]
      },
      "Provider6": {
        "description": "Anthropic, over the Messages API.\n\nAPPLICATION: the harness sets `ANTHROPIC_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `anthropic`.",
            "$ref": "#/$defs/Anthropic"
          },
          "api_key": {
            "description": "The API key, applied as `ANTHROPIC_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Anthropic": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "anthropic"
        ]
      },
      "Provider7": {
        "description": "Arcee AI.\n\nAPPLICATION: the harness sets `ARCEEAI_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `arcee`.",
            "$ref": "#/$defs/Arcee"
          },
          "api_key": {
            "description": "The API key, applied as `ARCEEAI_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Arcee": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "arcee"
        ]
      },
      "Provider8": {
        "description": "Microsoft Azure Foundry — a caller-supplied deployment, so the\nendpoint is as much the credential as the key is.\n\nAPPLICATION: the harness sets `AZURE_FOUNDRY_API_KEY` to\n[`api_key`](Self::api_key) and `AZURE_FOUNDRY_BASE_URL` to\n[`base_url`](Self::base_url) in the gateway's process environment\nbefore Hermes starts. Both are required: Hermes raises a hard\nauth error on a missing base URL. The Entra-ID mode is\ndeliberately absent — ambient Azure identity is not an argument.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `azure-foundry`.",
            "$ref": "#/$defs/AzureFoundry"
          },
          "base_url": {
            "description": "The deployment's endpoint, applied as\n`AZURE_FOUNDRY_BASE_URL`.",
            "type": "string"
          },
          "api_key": {
            "description": "The API key, applied as `AZURE_FOUNDRY_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "base_url",
          "api_key"
        ]
      },
      "AzureFoundry": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "azure-foundry"
        ]
      },
      "Provider9": {
        "description": "AWS Bedrock — AWS credentials, not a provider key.\n\nAPPLICATION: the harness sets the AWS SDK's own env vars in the\ngateway's process environment before Hermes starts, each to the\nmember of [`auth`](Self::auth) that carries it — see [`Auth`] for\nwhich — plus `AWS_REGION` to\n[`region`](Self::region) when present. These must be REAL\nprocess env: the botocore chain underneath never reads Hermes's\ndotenv.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `bedrock`.",
            "$ref": "#/$defs/Bedrock"
          },
          "auth": {
            "description": "The credential, in one of AWS's static shapes. See [`Auth`].",
            "$ref": "#/$defs/Auth"
          },
          "region": {
            "description": "The region, applied as `AWS_REGION`; absent = Hermes's own\ndefault (`us-east-1`).",
            "type": [
              "string",
              "null"
            ]
          }
        },
        "required": [
          "provider",
          "auth"
        ]
      },
      "Bedrock": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "bedrock"
        ]
      },
      "Auth": {
        "description": "One of AWS's static credential shapes: an object whose `type` names\nthe shape, in kebab-case, and whose other members are that shape's\ncredentials, every one required.\n\nThe rest of the botocore chain (profiles, container/IMDS roles,\nweb identity) is deliberately absent: those are facts about a\nmachine, and a request has no machine.",
        "oneOf": [
          {
            "description": "A Bedrock API key — the first credential the chain checks.",
            "type": "object",
            "properties": {
              "type": {
                "type": "string",
                "const": "bearer-token"
              },
              "bearer_token": {
                "description": "The key, applied as `AWS_BEARER_TOKEN_BEDROCK`.",
                "type": "string"
              }
            },
            "required": [
              "type",
              "bearer_token"
            ]
          },
          {
            "description": "Static SigV4 credentials.",
            "type": "object",
            "properties": {
              "type": {
                "type": "string",
                "const": "access-key"
              },
              "access_key_id": {
                "description": "The access key's id, applied as `AWS_ACCESS_KEY_ID`.",
                "type": "string"
              },
              "secret_access_key": {
                "description": "The secret access key, applied as `AWS_SECRET_ACCESS_KEY`.",
                "type": "string"
              }
            },
            "required": [
              "type",
              "access_key_id",
              "secret_access_key"
            ]
          },
          {
            "description": "Temporary SigV4 credentials.",
            "type": "object",
            "properties": {
              "type": {
                "type": "string",
                "const": "session-token"
              },
              "access_key_id": {
                "description": "The access key's id, applied as `AWS_ACCESS_KEY_ID`.",
                "type": "string"
              },
              "secret_access_key": {
                "description": "The secret access key, applied as `AWS_SECRET_ACCESS_KEY`.",
                "type": "string"
              },
              "session_token": {
                "description": "The session token, applied as `AWS_SESSION_TOKEN`.",
                "type": "string"
              }
            },
            "required": [
              "type",
              "access_key_id",
              "secret_access_key",
              "session_token"
            ]
          }
        ]
      },
      "Provider10": {
        "description": "CommandCode.\n\nAPPLICATION: the harness sets `COMMANDCODE_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `commandcode`.",
            "$ref": "#/$defs/Commandcode"
          },
          "api_key": {
            "description": "The API key, applied as `COMMANDCODE_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Commandcode": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "commandcode"
        ]
      },
      "Provider11": {
        "description": "CommandCode's Anthropic-dialect route.\n\nAPPLICATION: the harness sets `COMMANDCODE_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.\n(The same key as [`commandcode`](super::commandcode::Provider)\n— one credential, two wires.)",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `commandcode-anthropic`.",
            "$ref": "#/$defs/CommandcodeAnthropic"
          },
          "api_key": {
            "description": "The API key, applied as `COMMANDCODE_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "CommandcodeAnthropic": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "commandcode-anthropic"
        ]
      },
      "Provider12": {
        "description": "GitHub Copilot (token exchange).\n\nAPPLICATION: the harness sets `COPILOT_GITHUB_TOKEN` to\n[`github_token`](Self::github_token) in the gateway's process\nenvironment before Hermes starts; Hermes performs the\nGitHub-token → Copilot-api-token exchange on its own, and setting\nthe var also suppresses its `gh auth token` fallback.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `copilot`.",
            "$ref": "#/$defs/Copilot"
          },
          "github_token": {
            "description": "The GitHub token the exchange starts from, applied as\n`COPILOT_GITHUB_TOKEN`. An OAuth or fine-grained token\n(`gho_`/`ghu_`/`github_pat_`): Hermes rejects classic `ghp_`\nPATs.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "github_token"
        ]
      },
      "Copilot": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "copilot"
        ]
      },
      "Provider13": {
        "description": "Any OpenAI-compatible endpoint the caller names — the local\nruntimes' home (ollama, vllm, llama.cpp all alias onto it in\nHermes itself).\n\nAPPLICATION: the harness sets `CUSTOM_BASE_URL` to\n[`base_url`](Self::base_url) in the gateway's process environment\nbefore Hermes starts, and writes the same URL as `model.base_url`\nin the config it already owns. When [`api_key`](Self::api_key)\nis present it is written beside it as\n`model.api_key` — the config, not the environment, because\nHermes reads a custom key from no variable: the key is read\nfrom the config only, and only next to a configured URL. With no\nkey, Hermes supplies its own `no-key-required` placeholder — the\nkeyless case is the endpoint's business, not a protocol gap.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `custom`.",
            "$ref": "#/$defs/Custom"
          },
          "base_url": {
            "description": "The endpoint, applied as `CUSTOM_BASE_URL` and `model.base_url`.",
            "type": "string"
          },
          "api_key": {
            "description": "The API key the endpoint expects, written as `model.api_key`;\nabsent is the keyless endpoint.",
            "type": [
              "string",
              "null"
            ]
          }
        },
        "required": [
          "provider",
          "base_url"
        ]
      },
      "Custom": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "custom"
        ]
      },
      "Provider14": {
        "description": "DeepInfra.\n\nAPPLICATION: the harness sets `DEEPINFRA_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `deepinfra`.",
            "$ref": "#/$defs/Deepinfra"
          },
          "api_key": {
            "description": "The API key, applied as `DEEPINFRA_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Deepinfra": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "deepinfra"
        ]
      },
      "Provider15": {
        "description": "DeepSeek.\n\nAPPLICATION: the harness sets `DEEPSEEK_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `deepseek`.",
            "$ref": "#/$defs/Deepseek"
          },
          "api_key": {
            "description": "The API key, applied as `DEEPSEEK_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Deepseek": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "deepseek"
        ]
      },
      "Provider16": {
        "description": "Fireworks AI.\n\nAPPLICATION: the harness sets `FIREWORKS_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `fireworks`.",
            "$ref": "#/$defs/Fireworks"
          },
          "api_key": {
            "description": "The API key, applied as `FIREWORKS_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Fireworks": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "fireworks"
        ]
      },
      "Provider17": {
        "description": "Google Gemini (AI Studio).\n\nAPPLICATION: the harness sets `GEMINI_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.\nThe harness must NOT set `GOOGLE_API_KEY`, which Hermes\nchecks first.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `gemini`.",
            "$ref": "#/$defs/Gemini"
          },
          "api_key": {
            "description": "The API key, applied as `GEMINI_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Gemini": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "gemini"
        ]
      },
      "Provider18": {
        "description": "GMI Cloud.\n\nAPPLICATION: the harness sets `GMI_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `gmi`.",
            "$ref": "#/$defs/Gmi"
          },
          "api_key": {
            "description": "The API key, applied as `GMI_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Gmi": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "gmi"
        ]
      },
      "Provider19": {
        "description": "HuggingFace's inference router.\n\nAPPLICATION: the harness sets `HF_TOKEN` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `huggingface`.",
            "$ref": "#/$defs/Huggingface"
          },
          "api_key": {
            "description": "The access token, applied as `HF_TOKEN`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Huggingface": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "huggingface"
        ]
      },
      "Provider20": {
        "description": "Kilo Code's gateway.\n\nAPPLICATION: the harness sets `KILOCODE_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `kilocode`.",
            "$ref": "#/$defs/Kilocode"
          },
          "api_key": {
            "description": "The API key, applied as `KILOCODE_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Kilocode": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "kilocode"
        ]
      },
      "Provider21": {
        "description": "Moonshot's Kimi coding tier.\n\nAPPLICATION: the harness sets `KIMI_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `kimi-coding`.",
            "$ref": "#/$defs/KimiCoding"
          },
          "api_key": {
            "description": "The API key, applied as `KIMI_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "KimiCoding": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "kimi-coding"
        ]
      },
      "Provider22": {
        "description": "Moonshot's Kimi coding tier, China endpoint.\n\nAPPLICATION: the harness sets `KIMI_CN_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `kimi-coding-cn`.",
            "$ref": "#/$defs/KimiCodingCn"
          },
          "api_key": {
            "description": "The API key, applied as `KIMI_CN_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "KimiCodingCn": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "kimi-coding-cn"
        ]
      },
      "Provider23": {
        "description": "Meta's Model API (Muse Spark).\n\nAPPLICATION: the harness sets `MODEL_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `meta-ai`.",
            "$ref": "#/$defs/MetaAi"
          },
          "api_key": {
            "description": "The API key, applied as `MODEL_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "MetaAi": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "meta-ai"
        ]
      },
      "Provider24": {
        "description": "MiniMax.\n\nAPPLICATION: the harness sets `MINIMAX_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `minimax`.",
            "$ref": "#/$defs/Minimax"
          },
          "api_key": {
            "description": "The API key, applied as `MINIMAX_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Minimax": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "minimax"
        ]
      },
      "Provider25": {
        "description": "MiniMax, China endpoint.\n\nAPPLICATION: the harness sets `MINIMAX_CN_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `minimax-cn`.",
            "$ref": "#/$defs/MinimaxCn"
          },
          "api_key": {
            "description": "The API key, applied as `MINIMAX_CN_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "MinimaxCn": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "minimax-cn"
        ]
      },
      "Provider26": {
        "description": "MiniMax over OAuth. Single-use rotating refresh tokens, so the\ncredential REFRESHES: the arguments give the login once, the run\nrotates it, and the program keeps the rotated state in its own\ndatabase instead of silently burning the login. (Keyed MiniMax is\n[`minimax`](super::minimax::Provider) /\n[`minimax_cn`](super::minimax_cn::Provider).)\n\nAPPLICATION: the harness writes the login as the\n`providers.minimax-oauth` entry of `$HERMES_HOME/auth.json`\nbefore Hermes starts — provider selection rides the config the\nharness already owns, never the file's `active_provider`. On\ntoken refresh Hermes rewrites the entry in place; after the\ngateway exits the entry is read back as the run left it and\nkept for the next run.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `minimax-oauth`.",
            "$ref": "#/$defs/MinimaxOauth"
          },
          "oauth": {
            "description": "The login, as the arguments give it: the OAuth state document,\na JSON object, exactly as Hermes keeps the entry. Used until the\nprogram holds a refreshed one kept for this same value: see\n[`credentials`](crate::credentials).",
            "type": "object",
            "additionalProperties": true
          }
        },
        "required": [
          "provider",
          "oauth"
        ]
      },
      "MinimaxOauth": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "minimax-oauth"
        ]
      },
      "Provider27": {
        "description": "Nebius Token Factory.\n\nAPPLICATION: the harness sets `NEBIUS_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `nebius-token-factory`.",
            "$ref": "#/$defs/NebiusTokenFactory"
          },
          "api_key": {
            "description": "The API key, applied as `NEBIUS_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "NebiusTokenFactory": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "nebius-token-factory"
        ]
      },
      "Provider28": {
        "description": "Nous Research — the Portal, Hermes's home team. OAuth with\nsingle-use rotating refresh tokens, so the credential REFRESHES:\nthe arguments give the login once, the run rotates it, and the\nprogram keeps the rotated state in its own database instead of\nsilently burning the login.\n\nAPPLICATION: the harness writes the login as the\n`providers.nous` entry of `$HERMES_HOME/auth.json` before Hermes\nstarts — provider selection rides the config the harness already\nowns, never the file's `active_provider`, which Hermes treats as\na last-resort fallback. On token refresh Hermes rewrites the\nentry in place; after the gateway exits the entry is read back as\nthe run left it and kept for the next run.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `nous`.",
            "$ref": "#/$defs/Nous"
          },
          "oauth": {
            "description": "The login, as the arguments give it: the OAuth state document,\na JSON object, exactly as Hermes keeps the entry. Used until the\nprogram holds a refreshed one kept for this same value: see\n[`credentials`](crate::credentials).",
            "type": "object",
            "additionalProperties": true
          }
        },
        "required": [
          "provider",
          "oauth"
        ]
      },
      "Nous": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "nous"
        ]
      },
      "Provider29": {
        "description": "NovitaAI.\n\nAPPLICATION: the harness sets `NOVITA_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `novita`.",
            "$ref": "#/$defs/Novita"
          },
          "api_key": {
            "description": "The API key, applied as `NOVITA_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Novita": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "novita"
        ]
      },
      "Provider30": {
        "description": "NVIDIA NIM.\n\nAPPLICATION: the harness sets `NVIDIA_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `nvidia`.",
            "$ref": "#/$defs/Nvidia"
          },
          "api_key": {
            "description": "The API key, applied as `NVIDIA_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Nvidia": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "nvidia"
        ]
      },
      "Provider31": {
        "description": "Ollama Cloud (the hosted service, not a local ollama — that is\n[`custom`](super::custom::Provider)).\n\nAPPLICATION: the harness sets `OLLAMA_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `ollama-cloud`.",
            "$ref": "#/$defs/OllamaCloud"
          },
          "api_key": {
            "description": "The API key, applied as `OLLAMA_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "OllamaCloud": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "ollama-cloud"
        ]
      },
      "Provider32": {
        "description": "The ChatGPT Codex backend, over external OAuth. Single-use\nrotating refresh tokens, so the credential REFRESHES: the\narguments give the login once, the run rotates it, and the\nprogram keeps the rotated state in its own database instead of\nsilently burning the login.\n\nAPPLICATION: the harness writes the login as the\n`providers.openai-codex` entry of `$HERMES_HOME/auth.json` before\nHermes starts — provider selection rides the config the harness\nalready owns, never the file's `active_provider`. On token\nrefresh Hermes rewrites the entry in place; after the gateway\nexits the entry is read back as the run left it and kept for the\nnext run.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `openai-codex`.",
            "$ref": "#/$defs/OpenaiCodex"
          },
          "oauth": {
            "description": "The login, as the arguments give it: the OAuth state document,\na JSON object, exactly as Hermes keeps the entry. Used until the\nprogram holds a refreshed one kept for this same value: see\n[`credentials`](crate::credentials).",
            "type": "object",
            "additionalProperties": true
          }
        },
        "required": [
          "provider",
          "oauth"
        ]
      },
      "OpenaiCodex": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "openai-codex"
        ]
      },
      "Provider33": {
        "description": "OpenCode's free tier — keyless by design.\n\nAPPLICATION: nothing. Hermes short-circuits this provider to an\nanonymous placeholder before any credential check, so the marker\nis the whole argument. It takes no credential.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `opencode-free`.",
            "$ref": "#/$defs/OpencodeFree"
          }
        },
        "required": [
          "provider"
        ]
      },
      "OpencodeFree": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "opencode-free"
        ]
      },
      "Provider34": {
        "description": "OpenCode Go.\n\nAPPLICATION: the harness sets `OPENCODE_GO_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `opencode-go`.",
            "$ref": "#/$defs/OpencodeGo"
          },
          "api_key": {
            "description": "The API key, applied as `OPENCODE_GO_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "OpencodeGo": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "opencode-go"
        ]
      },
      "Provider35": {
        "description": "OpenCode Zen.\n\nAPPLICATION: the harness sets `OPENCODE_ZEN_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `opencode-zen`.",
            "$ref": "#/$defs/OpencodeZen"
          },
          "api_key": {
            "description": "The API key, applied as `OPENCODE_ZEN_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "OpencodeZen": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "opencode-zen"
        ]
      },
      "Provider36": {
        "description": "OpenRouter.\n\nAPPLICATION: the harness sets `OPENROUTER_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.\nHermes discards keys that do not start with `sk-or-`.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `openrouter`.",
            "$ref": "#/$defs/Openrouter"
          },
          "api_key": {
            "description": "The API key, applied as `OPENROUTER_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Openrouter": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "openrouter"
        ]
      },
      "Provider37": {
        "description": "Qwen's portal, over OAuth. Single-use rotating refresh tokens,\nso the credential REFRESHES: the arguments give the login once,\nthe run rotates it, and the program keeps the rotated state in\nits own database instead of silently burning the login.\n\nAPPLICATION: unlike the other OAuth providers this state is not\nHermes's own — it is the Qwen CLI's token file. The harness\nwrites the login to `~/.qwen/oauth_creds.json` at the REAL\nhome directory (Hermes hardcodes that path; it ignores\n`$HERMES_HOME`) before Hermes starts. On token refresh Hermes\nrewrites the creds file; after the gateway exits the file is read\nback as the run left it and kept for the next run.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `qwen-oauth`.",
            "$ref": "#/$defs/QwenOauth"
          },
          "oauth": {
            "description": "The login, as the arguments give it: the OAuth state document,\na JSON object, exactly as the Qwen CLI's token file holds it. Used until the\nprogram holds a refreshed one kept for this same value: see\n[`credentials`](crate::credentials).",
            "type": "object",
            "additionalProperties": true
          }
        },
        "required": [
          "provider",
          "oauth"
        ]
      },
      "QwenOauth": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "qwen-oauth"
        ]
      },
      "Provider38": {
        "description": "Ramp Router.\n\nAPPLICATION: the harness sets `RAMP_ROUTER_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `router`.",
            "$ref": "#/$defs/Router"
          },
          "api_key": {
            "description": "The API key, applied as `RAMP_ROUTER_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Router": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "router"
        ]
      },
      "Provider39": {
        "description": "StepFun's step plan.\n\nAPPLICATION: the harness sets `STEPFUN_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `stepfun`.",
            "$ref": "#/$defs/Stepfun"
          },
          "api_key": {
            "description": "The API key, applied as `STEPFUN_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Stepfun": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "stepfun"
        ]
      },
      "Provider40": {
        "description": "Upstage Solar.\n\nAPPLICATION: the harness sets `UPSTAGE_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `upstage`.",
            "$ref": "#/$defs/Upstage"
          },
          "api_key": {
            "description": "The API key, applied as `UPSTAGE_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Upstage": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "upstage"
        ]
      },
      "Provider41": {
        "description": "GCP Vertex AI — a service account, not an API key.\n\nAPPLICATION: the harness writes\n[`service_account_json`](Self::service_account_json) to a file\nunder the Hermes home and sets `VERTEX_CREDENTIALS_PATH` to it in\nthe gateway's process environment before Hermes starts; access\ntokens are minted from it per call. `VERTEX_PROJECT_ID` and\n`VERTEX_REGION` are set from the optional fields when present.\nAmbient application-default credentials are deliberately absent\n— those are facts about a machine, and a request has no machine.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `vertex`.",
            "$ref": "#/$defs/Vertex"
          },
          "service_account_json": {
            "description": "The service-account key document, as a JSON STRING holding the\ndocument's text verbatim (not the document as an object): the\nstring is what lands in the file.",
            "type": "string"
          },
          "project_id": {
            "description": "The project, applied as `VERTEX_PROJECT_ID`; absent = the\nproject named inside the service-account document.",
            "type": [
              "string",
              "null"
            ]
          },
          "region": {
            "description": "The region, applied as `VERTEX_REGION`; absent = Hermes's own\ndefault (`global`).",
            "type": [
              "string",
              "null"
            ]
          }
        },
        "required": [
          "provider",
          "service_account_json"
        ]
      },
      "Vertex": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "vertex"
        ]
      },
      "Provider42": {
        "description": "xAI.\n\nAPPLICATION: the harness sets `XAI_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `xai`.",
            "$ref": "#/$defs/Xai"
          },
          "api_key": {
            "description": "The API key, applied as `XAI_API_KEY`. The `x_search` toolset\nis applied under the same variable: an agent that names both\nnames one key, and two different keys are the registration's\nrefusal.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Xai": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "xai"
        ]
      },
      "Provider43": {
        "description": "Xiaomi MiMo.\n\nAPPLICATION: the harness sets `XIAOMI_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts.",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `xiaomi`.",
            "$ref": "#/$defs/Xiaomi"
          },
          "api_key": {
            "description": "The API key, applied as `XIAOMI_API_KEY`.",
            "type": "string"
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Xiaomi": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "xiaomi"
        ]
      },
      "Provider44": {
        "description": "Z.AI (GLM / Zhipu).\n\nAPPLICATION: the harness sets `GLM_API_KEY` to\n[`api_key`](Self::api_key) in the gateway's process environment\nbefore Hermes starts, and `GLM_BASE_URL` to\n[`base_url`](Self::base_url) when present.\n\nThe optional endpoint is the one such override in the vocabulary,\nand it earns its place: without a pinned base URL, Hermes's first\nuse fires a live probe across four candidate endpoints and caches\nthe winner to disk — a network round-trip at start, guessing at a\nfact the caller knows (which of Z.AI's global and CN surfaces\ntheir key belongs to).",
        "type": "object",
        "properties": {
          "provider": {
            "description": "The discriminator. Always `zai`.",
            "$ref": "#/$defs/Zai"
          },
          "api_key": {
            "description": "The API key, applied as `GLM_API_KEY`.",
            "type": "string"
          },
          "base_url": {
            "description": "The endpoint the key belongs to, applied as `GLM_BASE_URL`;\nabsent = Hermes's own endpoint probe.",
            "type": [
              "string",
              "null"
            ]
          }
        },
        "required": [
          "provider",
          "api_key"
        ]
      },
      "Zai": {
        "description": "[`Provider`]'s discriminator.\n\nOne variant, and the reason the [union](super::Provider) can be\nuntagged: no other provider's arguments can produce this value.",
        "type": "string",
        "enum": [
          "zai"
        ]
      },
      "Effort": {
        "description": "Hermes's reasoning ladder, whole:\n`none < minimal < low < medium < high < xhigh < max < ultra`.\n\nDeliberately NOT the five-tier `Effort` the claude_code and\ncodex agents share: a different upstream owns a different\nvocabulary — [`none`](Self::None) and [`ultra`](Self::Ultra)\nexist only here, `none` being Hermes's explicit\nreasoning-disabled sentinel (which is why the agent's field is\nan `Option`: absent means the provider's default, `none` means\noff, and those are different facts). Hermes clamps to each\nwire's supported subset itself, always to the nearest WEAKER\nlevel — a caller never has to know which rungs a given model\nexposes.",
        "oneOf": [
          {
            "description": "Reasoning explicitly disabled.",
            "type": "string",
            "const": "none"
          },
          {
            "description": "Least.",
            "type": "string",
            "const": "minimal"
          },
          {
            "description": "Less.",
            "type": "string",
            "const": "low"
          },
          {
            "description": "Balanced.",
            "type": "string",
            "const": "medium"
          },
          {
            "description": "More.",
            "type": "string",
            "const": "high"
          },
          {
            "description": "Above high, below max.",
            "type": "string",
            "const": "xhigh"
          },
          {
            "description": "As much as the model will spend.",
            "type": "string",
            "const": "max"
          },
          {
            "description": "Above even max, where a wire supports it.",
            "type": "string",
            "const": "ultra"
          }
        ]
      },
      "Toolsets": {
        "description": "Per-toolset switches over Hermes's configurable checklist — the\nlist its own configuration wizard manages, closed at the pin,\nand narrowed to what a REQUEST can actually make work.\n\nTwo field shapes, by whether the toolset takes arguments. A\ntoolset with nothing to configure is an `Option<bool>` where\nABSENT IS OFF — the same as `false` — so nothing is on by\nomission and Hermes's own API-server defaults are never\nconsulted. A toolset with arguments is an `Option` of its own\nstructure — absent is off, present is the switch thrown on WITH\nthat tool's endpoint facts and its credential, each documented in\nits own file with the mechanism the harness applies. A toolset\nwhose only need is a credential is a structure too: the\ncredential is its one member.\nEnabling a tool without its prerequisites is not a protocol\nerror — the tools simply fail as themselves when used.\n\nThese are the agent's LOCAL capabilities: what Hermes itself can\ndo beside the conversation. The caller's MCP tools are not in\nthis vocabulary and never need to be — each configured MCP\nserver becomes its own toolset in Hermes automatically, and the\ncontainer always wires the caller's in. The SKILLS toolset is\nnot here either, on purpose: whether the agent can browse skills\nfollows from whether the request mounted any, not from a switch\nthat could contradict that fact.\n\nWhat is deliberately ABSENT, and why, is [the module](super)'s\nto say.",
        "type": "object",
        "properties": {
          "web": {
            "description": "Web search and page extraction. See [`web`](super::web).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset"
              },
              {
                "type": "null"
              }
            ]
          },
          "browser": {
            "description": "Browser automation. See [`browser`](super::browser).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset2"
              },
              {
                "type": "null"
              }
            ]
          },
          "terminal": {
            "description": "Terminal and process control. Nothing to configure — the\ncontainer is the sandbox, and the local backend reads no\ncredentials.",
            "type": [
              "boolean",
              "null"
            ]
          },
          "file": {
            "description": "File operations: read, write, patch, search. Nothing to\nconfigure.",
            "type": [
              "boolean",
              "null"
            ]
          },
          "code_execution": {
            "description": "Code execution. Nothing of its own to configure — scripts\ncall other tools over RPC, and each called tool's own\narguments apply transitively.",
            "type": [
              "boolean",
              "null"
            ]
          },
          "vision": {
            "description": "Image analysis. Nothing to configure — analysis rides the\nrun's own inference provider.",
            "type": [
              "boolean",
              "null"
            ]
          },
          "video": {
            "description": "Video analysis. Nothing to configure — it rides the run's\nown inference provider, exactly as vision does.",
            "type": [
              "boolean",
              "null"
            ]
          },
          "image_gen": {
            "description": "Image generation over FAL. See [`image_gen`](super::image_gen).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset3"
              },
              {
                "type": "null"
              }
            ]
          },
          "video_gen": {
            "description": "Video generation over FAL. See [`video_gen`](super::video_gen).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset4"
              },
              {
                "type": "null"
              }
            ]
          },
          "x_search": {
            "description": "X (Twitter) search over the xAI API. See\n[`x_search`](super::x_search).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset5"
              },
              {
                "type": "null"
              }
            ]
          },
          "tts": {
            "description": "Text-to-speech. See [`tts`](super::tts).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset6"
              },
              {
                "type": "null"
              }
            ]
          },
          "todo": {
            "description": "Task planning (todo). Nothing to configure — the store is\nin-memory and the run's own.",
            "type": [
              "boolean",
              "null"
            ]
          },
          "session_search": {
            "description": "Searching past conversations. Nothing to configure — the\nlocal session database, credential-free. The database rides\nthe continuation whole, so the searchable past is the\nlineage's, not just this run's.",
            "type": [
              "boolean",
              "null"
            ]
          },
          "memory": {
            "description": "Hermes's own memory: the two capped files, `MEMORY.md` (the\nagent's notes) and `USER.md` (the user profile), injected into\nthe system prompt at session start and edited by the `memory`\ntool. Nothing to configure — and the files ride the\ncontinuation, so what the tool writes is what the next run\nstarts with. (External memory-provider plugins are a separate\nconfig switch the harness leaves off.)",
            "type": [
              "boolean",
              "null"
            ]
          },
          "homeassistant": {
            "description": "Home Assistant control. See\n[`homeassistant`](super::homeassistant).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset7"
              },
              {
                "type": "null"
              }
            ]
          },
          "spotify": {
            "description": "Spotify control. See [`spotify`](super::spotify).",
            "anyOf": [
              {
                "$ref": "#/$defs/Toolset8"
              },
              {
                "type": "null"
              }
            ]
          }
        }
      },
      "Toolset": {
        "description": "Web search and page extraction, with its arguments. The field\nbeing absent from [`Toolsets`](super::Toolsets) is Hermes's own\ndefault for this toolset; present is the switch thrown on.\n\nTwo roles, two slots: [`search`](Self::search) is what answers\nqueries, [`extract`](Self::extract) is what turns a page into\ntext — different tools, different backends, independently\nkeyed. Each slot names ONE backend, and a keyed one carries its\nkey beside its name; a slot left absent runs on Hermes's keyless\nfree-tier ring, which needs nothing — the keys buy quality and\nquota, not existence. Every combination is coherent, the empty\nobject included.",
        "type": "object",
        "properties": {
          "search": {
            "description": "The search backend, one of [`Search`]'s; absent = the\nkeyless ring.",
            "anyOf": [
              {
                "$ref": "#/$defs/Search"
              },
              {
                "type": "null"
              }
            ]
          },
          "extract": {
            "description": "The extraction backend, as [`Extract`] names it; absent = the\nkeyless ring.",
            "anyOf": [
              {
                "$ref": "#/$defs/Extract"
              },
              {
                "type": "null"
              }
            ]
          }
        }
      },
      "Search": {
        "description": "One search backend. Untagged — a keyed backend is an object\ncarrying its name and its key, a self-hosted SearXNG is an object\ncarrying its address — and the two share no member, so no marker\nis needed.\n\nOne backend, deliberately: Hermes can pool several keys as\nfallbacks for each other, but a vocabulary where extra keys\nquietly change behavior is the environment-dependent meaning\nthis module keeps rejecting. The caller names the backend; the\nkeyless ring remains the fallback story. The harness applies the\nkeyed backend's key in the gateway's process environment, or\nSearXNG's address, and pins `web.search_backend` to the named\nprovider in the config it owns.",
        "anyOf": [
          {
            "description": "A keyed backend, by name, with its key.",
            "type": "object",
            "properties": {
              "backend": {
                "description": "The backend: see [`Keyed`].",
                "$ref": "#/$defs/Keyed"
              },
              "api_key": {
                "description": "The backend's API key, applied under the variable\n[`Keyed`] names for it.",
                "type": "string"
              }
            },
            "required": [
              "backend",
              "api_key"
            ]
          },
          {
            "description": "A self-hosted SearXNG instance, applied as `SEARXNG_URL` —\nthe one backend whose argument is an address, and no key.",
            "type": "object",
            "properties": {
              "searxng_url": {
                "description": "The instance.",
                "type": "string"
              }
            },
            "required": [
              "searxng_url"
            ]
          }
        ]
      },
      "Keyed": {
        "description": "The keyed search backends, by Hermes's own plugin names.\nKebab-case on the wire. Each variant says the variable its key is\napplied under, in the gateway's process environment.",
        "oneOf": [
          {
            "description": "Tavily. Its key is applied as `TAVILY_API_KEY`.",
            "type": "string",
            "const": "tavily"
          },
          {
            "description": "Exa. Its key is applied as `EXA_API_KEY`.",
            "type": "string",
            "const": "exa"
          },
          {
            "description": "Parallel. Its key is applied as `PARALLEL_API_KEY`.",
            "type": "string",
            "const": "parallel"
          },
          {
            "description": "Keenable. Its key is applied as `KEENABLE_API_KEY`.",
            "type": "string",
            "const": "keenable"
          },
          {
            "description": "Brave, on its free plan. Its key is applied as\n`BRAVE_SEARCH_API_KEY`.",
            "type": "string",
            "const": "brave-free"
          }
        ]
      },
      "Extract": {
        "description": "The extraction backend, with its key. The harness applies the\nkey in the gateway's process environment and pins\n`web.extract_backend` to the named backend.",
        "type": "object",
        "properties": {
          "backend": {
            "description": "The backend: see [`ExtractBackend`].",
            "$ref": "#/$defs/ExtractBackend"
          },
          "api_key": {
            "description": "The backend's API key, applied under the variable\n[`ExtractBackend`] names for it.",
            "type": "string"
          }
        },
        "required": [
          "backend",
          "api_key"
        ]
      },
      "ExtractBackend": {
        "description": "The keyed extraction backends, by Hermes's own plugin names —\nsingle-variant today because Hermes has one keyed extractor at\nthis pin. Kebab-case on the wire.",
        "oneOf": [
          {
            "description": "Firecrawl. Its key is applied as `FIRECRAWL_API_KEY`.",
            "type": "string",
            "const": "firecrawl"
          }
        ]
      },
      "Toolset2": {
        "description": "Browser automation, with its arguments. The field being absent\nfrom [`Toolsets`](super::Toolsets) is Hermes's own default for\nthis toolset; present is the switch thrown on.\n\nThe one slot is optional because the default backend is the\ncontainer's own headless Chromium, which needs nothing — the\nslot points the toolset at a browser somewhere else instead,\nand the empty object is the local browser, coherently.",
        "type": "object",
        "properties": {
          "remote": {
            "description": "The remote backend, one of [`Remote`]'s; absent = the local\nheadless Chromium.",
            "anyOf": [
              {
                "$ref": "#/$defs/Remote"
              },
              {
                "type": "null"
              }
            ]
          }
        }
      },
      "Remote": {
        "description": "One remote browser backend. Untagged — Browserbase is an object\ncarrying its key and its project, a raw endpoint is an object\ncarrying its address — and the two share no member, so no marker\nis needed. One slot for both because they are the same role:\nBrowserbase IS a CDP provider, and a request naming a raw\nendpoint and a managed one would be contradicting itself.",
        "anyOf": [
          {
            "description": "Browserbase. The pair is one credential, applied in the\ngateway's process environment, and the harness pins\n`browser.cloud_provider: browserbase`.",
            "type": "object",
            "properties": {
              "api_key": {
                "description": "The API key, applied as `BROWSERBASE_API_KEY`.",
                "type": "string"
              },
              "project_id": {
                "description": "The project's id, applied as `BROWSERBASE_PROJECT_ID`.",
                "type": "string"
              }
            },
            "required": [
              "api_key",
              "project_id"
            ]
          },
          {
            "description": "Any browser reachable over CDP, applied as\n`BROWSER_CDP_URL`. No credential.",
            "type": "object",
            "properties": {
              "cdp_url": {
                "description": "The endpoint.",
                "type": "string"
              }
            },
            "required": [
              "cdp_url"
            ]
          }
        ]
      },
      "Toolset3": {
        "description": "Image generation over FAL, the built-in path (Hermes's other\nimage providers — openai, krea, deepinfra, xai — are deliberately\nabsent at this pin). The field being absent from\n[`Toolsets`](super::Toolsets) is the toolset off; present is the\nswitch thrown on, and the harness pins `image_gen.provider: fal`.\nGeneration has no keyless path, so the switch and the key are one\nask.",
        "type": "object",
        "properties": {
          "fal_key": {
            "description": "The FAL key, applied as `FAL_KEY` in the gateway's process\nenvironment. Video generation is applied under the same\nvariable: an agent that names both names one key, and two\ndifferent keys are the registration's refusal.",
            "type": "string"
          }
        },
        "required": [
          "fal_key"
        ]
      },
      "Toolset4": {
        "description": "Video generation over FAL — the same deliberate one-provider\nscope as image generation. The field being absent from\n[`Toolsets`](super::Toolsets) is the toolset off; present is the\nswitch thrown on, and the harness pins `video_gen.provider: fal`.",
        "type": "object",
        "properties": {
          "fal_key": {
            "description": "The FAL key, applied as `FAL_KEY` in the gateway's process\nenvironment. Image generation is applied under the same\nvariable: an agent that names both names one key, and two\ndifferent keys are the registration's refusal.",
            "type": "string"
          }
        },
        "required": [
          "fal_key"
        ]
      },
      "Toolset5": {
        "description": "X (Twitter) search over the xAI API. The field being absent from\n[`Toolsets`](super::Toolsets) is the toolset off; present is the\nswitch thrown on.\n\nThe key path ONLY, deliberately: Hermes's own dispatch prefers\nthe key, and the xAI subscription OAuth bearer answers this tool\nin a degraded no-citation mode — the refreshing login is a worse\nproduct here, not a missing feature.",
        "type": "object",
        "properties": {
          "api_key": {
            "description": "The xAI API key, applied as `XAI_API_KEY` in the gateway's\nprocess environment. The xai provider is applied under the\nsame variable: an agent that names both names one key, and\ntwo different keys are the registration's refusal.",
            "type": "string"
          }
        },
        "required": [
          "api_key"
        ]
      },
      "Toolset6": {
        "description": "Text-to-speech, with its arguments. The field being absent from\n[`Toolsets`](super::Toolsets) is Hermes's own default for this\ntoolset; present is the switch thrown on.\n\nThe ElevenLabs key is OPTIONAL by the keyless-floor rule:\nHermes's default voice is edge-tts, which needs nothing — the\nempty object is speech on the free voice, coherently. The key is\nthe upgrade, not the existence.",
        "type": "object",
        "properties": {
          "elevenlabs_api_key": {
            "description": "ElevenLabs as the voice: its API key, applied as\n`ELEVENLABS_API_KEY` in the gateway's process environment, and\nthe harness selects the provider (`tts.provider: elevenlabs` in\nthe config it owns). Absent is the free voice. Hermes's other\nkeyed voices are deliberately absent at this pin.",
            "type": [
              "string",
              "null"
            ]
          }
        }
      },
      "Toolset7": {
        "description": "Home Assistant control, with its arguments. The field being\nabsent from [`Toolsets`](super::Toolsets) is Hermes's own\ndefault for this toolset; present is the switch thrown on.\n\nThe url is REQUIRED here even though Hermes treats it as\noptional: its fallback is `homeassistant.local`, an mDNS name\nthat is dead inside a container — an instance the caller does\nnot name is an instance this run cannot reach.",
        "type": "object",
        "properties": {
          "url": {
            "description": "The instance, applied as `HASS_URL` in the gateway's\nprocess environment.",
            "type": "string"
          },
          "token": {
            "description": "The long-lived access token, static by Home Assistant's own\ndesign and never rotated, applied as `HASS_TOKEN` in the\ngateway's process environment.",
            "type": "string"
          }
        },
        "required": [
          "url",
          "token"
        ]
      },
      "Toolset8": {
        "description": "Spotify control, with its arguments. Its login REFRESHES: Hermes\nrefreshes the PKCE state on effectively every Spotify tool call\nand rewrites the store each time, so the arguments give the login\nonce and the program keeps its rotated form in its own database,\nfor the next run. The field being absent from\n[`Toolsets`](super::Toolsets) is Hermes's own default for this\ntoolset; present is the switch thrown on.\n\nAPPLICATION: the harness sets `HERMES_SPOTIFY_CLIENT_ID` to\n[`client_id`](Self::client_id) in the gateway's process\nenvironment, and writes the login as the\n`providers.spotify` entry of `$HERMES_HOME/auth.json` (Hermes\nkeeps this entry inert for provider selection by its own\ndesign); after the gateway exits the entry is read back as the\nrun left it and kept for the next run.",
        "type": "object",
        "properties": {
          "client_id": {
            "description": "The caller's own Spotify app (PKCE — there is no client\nsecret, and Hermes ships no default app). Static and public.",
            "type": "string"
          },
          "oauth": {
            "description": "The login, as the arguments give it: the login document, a\nJSON object, exactly as Hermes keeps the entry. Used until the\nprogram holds a refreshed one kept for this same value: see\n[`credentials`](crate::credentials).",
            "type": "object",
            "additionalProperties": true
          }
        },
        "required": [
          "client_id",
          "oauth"
        ]
      },
      "Template": {
        "description": "One tool container an agent's program depends on: everything the\ncaller needs to deploy it that the tool's image does not say for\nitself, as fields and not as words. A tool container depends on\nnothing.\n\nA [`Container`](crate::shared::containers::request::Container) is an\nimage, two limits, mounts and arguments. The image and the\narguments are here, member for member. The limits are the image's\nown — the `memory` and the `disk` of its\n[document](crate::shared::containers::info::Document) — and what\nthis adds to each. The mounts are of two kinds, and a declaration\nmay name both:\n\n1. **The caller's volumes.** A [`provider`](Self::provider) the\n   tool runs on with the volumes of it the tool mounts, and files\n   and directories of providers' volumes served live over FUSE —\n   [`fuse_file_mounts`](Self::fuse_file_mounts) and\n   [`fuse_directory_mounts`](Self::fuse_directory_mounts) — each\n   named as a daemon's own tool template names it.\n2. **The agent's own files and directories.**\n   [`agent_fuse_file_mounts`](Self::agent_fuse_file_mounts) and\n   [`agent_fuse_directory_mounts`](Self::agent_fuse_directory_mounts),\n   each a path in the agent container served live at a path in the\n   tool container: the caller serves the agent container, a\n   `containers::fuse_serve` of the path, and mounts the tool, a\n   `fuse::mount` answered from it.\n\n# What the image says, and this does not\n\nThe image is a tool's: its document's `type` is `tool`, and a\ndeclaration of an agent's image is the registration's error. The\nsame image may be made into a standalone tool as well, from a tool\ntemplate; that is no bar to declaring it here. That document, and\nnot this, says:\n\n1. How the tool is kept running, its\n   [`mode`](crate::shared::containers::info::Mode): lazy or eager.\n2. How far it is shared, its\n   [`scope`](crate::shared::containers::info::Scope): one per\n   agent, or one for all.\n3. The memory and the disk it needs.\n\nSo two agents that declare one image declare one kind of tool, and\nno declaration says of an image what the image does not.\n\n# The agent's mounts are a lazy tool's of one agent\n\nAn agent mount is the declaring agent's own path, so there must be\none agent whose path it is, and that agent's run must be the\ntool's: only an image whose `mode` is `lazy` and whose `scope` is\n`instance` is declared with any. A declaration that names an agent\nmount of an image of any other mode or scope is the registration's\nerror.\n\n# The volumes are any tool's\n\nA provider and a volume mount are declared of an image of any\nmode and any scope. The rules, each the registration's error where\nit is not kept:\n\n1. **A provider only with volume mounts.** A\n   [`provider`](Self::provider) with no volume mount is refused. A\n   tool that names a provider runs on it and on no other; a tool\n   that names none runs where the caller chooses.\n2. **What is named exists.** The provider, and the provider of\n   every FUSE mount, is one the caller knows; every volume named is\n   one its provider lists when the agent registers; every volume is\n   served as the mount asks; and a mount of a volume on another\n   daemon names a record the caller has.\n3. **No permission is asked.** Naming a volume here takes no\n   `mount` over it, and naming another daemon's takes no `relay`\n   over its record: a declaration is the image's, and is deployed\n   as declared.\n4. **Held while declared.** A volume, a provider and another\n   daemon's record that the template names are in use for as long\n   as some agent's latest registration declares the template, and\n   none is deleted until no agent's does: an agent that registers\n   again without it, or is deleted, declares it no longer.\n\nWhat the tool may ask of the caller is not here: the tool's own\nprogram declares it at its registration, every time it starts, as a\nstandalone tool's does — see the `permissions` of the\n[`register`](crate::container_proxy::inside::register) answer.\n\nThere are no instructions: everything the caller deploys is a\nfield, and the caller needs no prose to choose it. The daemon's\nown tool templates are another thing: a record the daemon keeps,\nnamed by a hash, made by a request, of a tool's image, run as a standalone tool;\nthis is what an agent's program declares and a caller deploys.\n\nThere is no name. A dependency is named by its ID: the lowercase\nhexadecimal SHA-256 of its [`canonical`](crate::shared::canonical)\nbytes — this template as compact JSON, absent members omitted, the\nimage's `references` absent too, every object key sorted at every\ndepth, the `arguments` and the mounts included — sixty-four characters, which the caller computes over\n[`hashed`](Self::hashed). Two declarations with one id are one\ndependency, and a list that declares one twice is refused; the same\ntemplate deployed for the same agent, on whatever provider, is the\nsame dependency, and the same template declared under the same\nscope key, by whatever agent, is the same tool. The caller labels\nthe tool's MCP tools by the id when it merges lists, and the\nprogram knows which tool serves each by the keys under `_meta`, see\n[`shared::mcp`](crate::shared::mcp).",
        "type": "object",
        "properties": {
          "image": {
            "description": "The image: a digest and its references, as a\n`containers::tools::run` request names one. A dependency tool's.",
            "$ref": "#/$defs/Image"
          },
          "extra_memory": {
            "description": "The memory the tool container has beyond what its image says it\nneeds, in bytes. `0` gives it what the image needs and no more.\nThe container's limit is the image's own `memory` and this,\nsummed: a sum past 2 to the power 64 less 1 is the\nregistration's error.",
            "type": "integer",
            "format": "uint64",
            "minimum": 0
          },
          "extra_disk": {
            "description": "The bytes the tool container may write beyond what its image\nsays it needs. `0` gives it what the image needs and no more.\nThe container's limit is the image's own `disk` and this,\nsummed, as [`extra_memory`](Self::extra_memory) is.",
            "type": "integer",
            "format": "uint64",
            "minimum": 0
          },
          "arguments": {
            "description": "The arguments the tool container is registered with — the\n`arguments` of the run request that makes it, verbatim."
          },
          "provider": {
            "description": "The one provider the tool container runs on, and the volumes of\nthat provider it mounts: see [`Provider`]. Named only with at\nleast one volume mount. Absent, the caller chooses a provider\nat each start, and the tool mounts no volume of one directly.\nAbsent from the JSON when absent here.",
            "anyOf": [
              {
                "$ref": "#/$defs/Provider45"
              },
              {
                "type": "null"
              }
            ]
          },
          "fuse_file_mounts": {
            "description": "Files of providers' volumes served live across the caller,\nmounted one each over FUSE into the tool container: see\n[`FuseMount`]. Of an image of any mode and scope. Absent when\nempty.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/FuseMount"
            }
          },
          "fuse_directory_mounts": {
            "description": "Directories of providers' volumes served live across the\ncaller, mounted one each over FUSE into the tool container: see\n[`FuseMount`]. Of an image of any mode and scope. Absent when\nempty.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/FuseMount"
            }
          },
          "agent_fuse_file_mounts": {
            "description": "Files of the agent container served live into the tool\ncontainer, one each over FUSE: see [`Mount`]. The agent's path\nnames a file; the tool's path is where it appears. Only of an\nimage whose `mode` is `lazy` and whose `scope` is `instance`.\nAbsent when empty.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/Mount"
            }
          },
          "agent_fuse_directory_mounts": {
            "description": "Directories of the agent container served live into the tool\ncontainer, one each over FUSE: see [`Mount`]. The agent's path\nnames a directory, whose whole tree the tool sees; the tool's\npath is where it appears. Only of an image whose `mode` is\n`lazy` and whose `scope` is `instance`. Absent when empty.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/Mount"
            }
          },
          "expose": {
            "description": "What of the tool is reached at a public URL: see\n[`expose`](crate::daemon::expose). Of an image of any mode and\nscope. Open for as long as some agent's latest registration\ndeclares the template. Absent when empty.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/Expose"
            }
          }
        },
        "required": [
          "image",
          "extra_memory",
          "extra_disk",
          "arguments"
        ]
      },
      "Image": {
        "description": "The image, by its manifest digest and the references under which\nits bytes may be fetched — what\n[`images::read`](crate::provider::endpoints::images::read::client::request::Frame)\nasks about, so a read scope that came back held names an image a\nrun can ask for, with nothing to translate between them. The same\nvalue is the whole of the shared\n[`oci::has`](crate::shared::containers::oci::has) request a\nprovider asks a caller on a run, and the image every\n[`oci::prove`](crate::shared::containers::oci::prove) ask on a\nscope naming it is over.\n\n# The digest is the image\n\nA digest cannot be repointed at different content, so an image\nmeans the same bytes every time, wherever they come from. That is\nthe whole of what the wire asserts: the provider runs the image\nthe digest names and no other. The references are not the image:\nthe same bytes sit under different names on different registries,\nand an id that hashes an image hashes it with none — see\n[`hashed`](Self::hashed).\n\n# Where the bytes come from\n\nA provider looks in the caller's own Store first, by digest alone —\nthe images the caller\n[built](crate::provider::endpoints::images::build) or\n[pushed](crate::provider::endpoints::images::push) on it, and no\nother caller's. Failing that it asks any referenced registry its\nown policy lists, with the credential it holds for it, and ignores\na reference naming one it does not; and failing that it takes the\nimage from the caller — asking on the run scope whether the caller\nholds it, naming this image, and, when it does, for its manifest\nand blobs, then for the proof that it holds it, see\n[`oci`](crate::shared::containers::oci). The order, and which\nanswered, is stated on\n[`Source`](crate::shared::containers::response::Source), which the\nrun's answer carries. A caller need not hold what it names; one\nthat does answers so when asked.",
        "type": "object",
        "properties": {
          "digest": {
            "description": "The manifest digest, `<algorithm>:<hex>`.\n\nWhat identifies the image: a runtime hashes what it pulls, so\na source serving other bytes under it fails before anything\nruns.",
            "type": "string"
          },
          "references": {
            "description": "Where the bytes may be fetched, each a registry and a path\nthere: see [`Reference`]. Absent when there are none, and then\nthe provider has only what it holds and what the caller holds.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/Reference"
            }
          }
        },
        "required": [
          "digest"
        ]
      },
      "Reference": {
        "description": "One place the bytes an image's digest names may be fetched from: a\nregistry, and the repository path there. A reference locates and\ndoes not identify — the digest does — so an image may carry none,\none or several, and two images with one digest are one image\nwhatever each lists. A provider asks a referenced registry only\nwhere its own policy lists that registry, with the credential it\nholds for it, and ignores a reference naming one it does not.",
        "type": "object",
        "properties": {
          "registry": {
            "description": "The registry's host, as a reference names it before its first\n`/`: `docker.io`, `ghcr.io`, `registry.example.com:5000`. No\nscheme and no path.",
            "type": "string"
          },
          "name": {
            "description": "The repository path at that registry — `library/nginx`,\n`myorg/myimage`. No host and no tag: the image is\n`<registry>/<name>@<digest>` there.\n\nIt lands in a reference by concatenation wherever a provider\npulls from, so a provider refuses one that is not a repository\npath and normalizes nothing.",
            "type": "string"
          }
        },
        "required": [
          "registry",
          "name"
        ]
      },
      "Provider45": {
        "description": "Pin every agent, or every tool, made from a template to one\nprovider, and mount that provider's volumes in each. Named on a\n[template](crate::daemon::template::Template), and fixed with it.\n\nA volume is a provider's own: named in that provider's listing,\nkept on that provider's disk, and meaning nothing to any other.\nSo a container that mounts volumes can run on one provider only,\nthe one the volumes belong to, and this is where a template says\nso — the provider by its [`Identity`], as the daemon knows it, and\nthe mounts by that provider's names. A template without one leaves\nthe provider to the create, which names it by its identity alone,\nits volume mounts beside it: see\n[`Inner`](crate::daemon::create::Inner).\n\n# The identity is the daemon's\n\nThe same object the agent's log names a provider by, in an\n[`active`](crate::daemon::agent_log::Active)\nitem: its `(issuer, subject)`. A provider the daemon does not\naccept by that identity is the template create's error.",
        "type": "object",
        "properties": {
          "identity": {
            "description": "Which provider. See [`Identity`].",
            "$ref": "#/$defs/Peer"
          },
          "volume_mounts": {
            "description": "Volumes of that provider, made visible inside the container.\n\nOrdered, and applied in order. See [`VolumeMount`] for how one\nis named without a host path; the `volume_name` is a name in the\ndaemon's listing from THAT provider. No mount's path, in any\nlist of the template or of a create from it, is a prefix of\nanother's: mounting INTO a directory the image owns is the\npoint, and mounts stacking on each other is not. Empty is the\ntemplate create's error: a template names a provider only for\nthe volumes of it that it mounts. Every volume named is one the\nprovider lists when the template is made, and the template\nholds it from then until the template is deleted: no volume a\nlive template names is deleted.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/VolumeMount"
            }
          }
        },
        "required": [
          "identity"
        ]
      },
      "Peer": {
        "description": "The identity the other end's token established: its issuer and its\nsubject, as its [`Authenticator`](super::Authenticator) verified\nthem.\n\nThe one identity of every party: a daemon's account, a provider a\ndaemon is connected to, a daemon a provider serves. On the wire, as\nJSON, `{\"issuer\": …, \"subject\": …}`.",
        "type": "object",
        "properties": {
          "issuer": {
            "description": "The token's `iss`.",
            "type": "string"
          },
          "subject": {
            "description": "The token's `sub`.",
            "type": "string"
          }
        },
        "required": [
          "issuer",
          "subject"
        ]
      },
      "VolumeMount": {
        "description": "A volume of the provider the agent is pinned to, mounted into the\nagent's container. Named on the create's\n[`Provider`](super::Provider), never on the create itself: a\nvolume is one provider's, and so is an agent that mounts one. A\nvolume of any other provider reaches the container as a\n[`FuseMount`](super::FuseMount), served across by the daemon.\n\nHost side first, then the container side — source before\ndestination, the order a mount reads in everywhere else.\n\n# Why the host side is a name and an offset\n\nBecause a host path is not something a caller is allowed to\nstate. [`volume_name`](Self::volume_name) is a volume's name as it\nwas published, and [`volume_relative_path`](Self::volume_relative_path)\ndescends from wherever that maps to — so a caller reaches a\nsubdirectory of something it was offered, and nothing else. A\nname is resolved and then descended, never validated: a caller\ncannot escape upward, because there is no component it can write\nthat means \"up\" — the offset is components, and `..` is a name,\nnot an instruction.\n\n# What becomes of the changes is the volume's\n\nNot here. Whether what the container writes into the volume is in\nthe volume when the container ends, discarded with the container,\nor refused inside it is the volume's own [`Mode`], stated when the\nvolume was made and changed only by an edit of it — the same for\nevery container that mounts it, and not a mount's to say; a mount\nonly states which mode it means the volume to have. So is how\nmany may hold it: any number of containers and FUSE serves for an\nephemeral or a read-only volume, one at a time for a persistent\none.",
        "type": "object",
        "properties": {
          "volume_name": {
            "description": "Which volume, by the name the provider's listing gives it.\nNaming it takes the `mount` grant over it: see\n[`grant`](crate::daemon::grant).",
            "type": "string"
          },
          "volume_relative_path": {
            "description": "How far into that volume to start, as path components\nrelative to it.\n\nEmpty mounts the volume itself, which is the common case;\nanything else mounts a subdirectory of it.",
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "volume_mode": {
            "description": "The mode the volume is meant to be in: `persistent`, it keeps\nwhat is written into it; `ephemeral`, every change is discarded\nafterwards, with the container or with the FUSE serve; `read_only`,\nnothing changes it. The mode is the volume's own, on its\nprovider — its listing reports it,\n[`volumes::create`](crate::provider::endpoints::volumes::create)\nstates it and\n[`volumes::edit`](crate::provider::endpoints::volumes::edit)\nchanges it; see [`Mode`] — and this states which mode this\nmount means the volume to have. The daemon sends it to the\nprovider with the mount, and a volume in another mode refuses\nthe run — or, for a mount served across providers, its FUSE serve —\nwhich is the agent's or tool's start error; nothing changes a\nvolume's mode but a `volumes edit`.",
            "$ref": "#/$defs/Mode"
          },
          "overlay_disk": {
            "description": "The most bytes the mount's own layer may hold, for an\nephemeral volume: present exactly when\n[`volume_mode`](Self::volume_mode) is `ephemeral`, absent\notherwise, and a mount that has it or lacks it the other way\nround is the create's error, as a\n[`FuseMount`](super::FuseMount)'s is. The daemon carries it\ninto the mount of the run it asks of the provider, so it is\nthat mount's rule: the provider sets the bytes aside for the\ncontainer's life, out of the one capacity the container's\n`disk` is set aside from, and refuses the run when it cannot;\nand a write inside the container that would take the layer\npast them fails. `0` is a volume nothing can be written into.",
            "type": [
              "integer",
              "null"
            ],
            "format": "uint64",
            "minimum": 0
          },
          "container_path": {
            "description": "Where it appears inside the container, as path components from\nthe container's root.\n\nEmpty means the root itself, which is refused — the image's\nown filesystem is there.",
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "volume_name",
          "volume_relative_path",
          "volume_mode",
          "container_path"
        ]
      },
      "Mode": {
        "description": "What becomes of a change to a volume — kept, discarded, or never\nmade — and so who may hold the volume at once.\n\nA fact of the volume: stated by a\n[`create`](super::create::client::request::Frame::mode), reported\nby a [`listing`](super::list::server::response::Volume::mode),\nchanged only by an [`edit`](super::edit::client::request::Change::Mode)\nunder the exclusive hold, and never a mount's or a FUSE serve's to\nchange. Each STATES the mode it means the volume to have — a run's\nevery [mount](crate::shared::containers::request::VolumeMount::mode),\na [`fuse_serve`](super::fuse_serve)'s request — and a volume in another mode\nrefuses it,\n[`VolumeMode`](crate::shared::containers::response::VolumeMode), so\nthat every container that mounts the volume and every FUSE serve of it\nruns under the mode it meant, and the mode does not change under\nit.\n\n| mode | a container's writes | a FUSE serve's mutations | at rest ([`write`](mod@super::write)) | who may hold it |\n|------|----------------------|---------------------|--------------------|-----------------|\n| [`Persistent`](Self::Persistent) | in the volume when the container ends | in the volume | the file lands | up to any number of running containers at once, or ONE FUSE serve, never both |\n| [`Ephemeral`](Self::Ephemeral) | discarded with the container; every container starts from the volume as it is | taken into a layer of the FUSE serve's own, discarded at the finish; every FUSE serve starts from the volume as it is | the file lands | up to any number of containers and FUSE serves at once |\n| [`ReadOnly`](Self::ReadOnly) | refused inside the container | refused, [`ReadOnly`](crate::shared::containers::fuse::ack::Frame::ReadOnly) | the file lands | up to any number of containers and FUSE serves at once |\n\n# Many containers, or one FUSE serve\n\nA persistent volume may be mounted in any number of running\ncontainers at once — each may name it at several container paths\nin one run — and every one of them mounts the one volume: a\nchange any of them makes is in the volume for every other, as the\nvolume's filesystem makes it visible, and the order of changes\nmade at once is the filesystem's. It has at most one FUSE serve\nat a time, and never a FUSE serve beside a running container: a\nserve is the one writer of the volume's bytes, where a container\nis one of any number on one filesystem. An ephemeral or a\nread-only volume may be mounted in any number of running\ncontainers and served on any number of scopes at once, beside one\nanother. That is the MOST a mode allows; how much\nof it a provider does for each mode is its\n[`info`](crate::provider::endpoints::info)'s capability for the\nmode — `mount`, `fuse_serve`, `mount_many`, `fuse_serve_many`,\n`mount_and_fuse_serve` — and a run or a FUSE serve that would be\none holder more than the provider allows is refused: the run with\n[`VolumeMounted`](crate::shared::containers::response::VolumeMounted)\nor\n[`VolumeFuseServed`](crate::shared::containers::response::VolumeFuseServed),\nthe FUSE serve with its own\n[`Mounted`](super::fuse_serve::server::response::Frame::Mounted) or\n[`FuseServed`](super::fuse_serve::server::response::Frame::FuseServed).\nEither way, nothing examines, reads, writes, walks, resizes or\ndeletes a volume while anything holds it, and the run or the FUSE\nserve that would start meanwhile is refused as held.\n\n# On the wire\n\nOne postcard varint — `0` persistent, `1` ephemeral, `2` read\nonly — wherever a volume frame carries it; the strings\n`persistent`, `ephemeral` and `read_only` as JSON.",
        "oneOf": [
          {
            "description": "Every change is kept. Discriminant `0`.",
            "type": "string",
            "const": "persistent"
          },
          {
            "description": "Every change is taken and discarded afterwards: with the\ncontainer, or with the FUSE serve. Discriminant `1`.",
            "type": "string",
            "const": "ephemeral"
          },
          {
            "description": "No change is made. Discriminant `2`.",
            "type": "string",
            "const": "read_only"
          }
        ]
      },
      "FuseMount": {
        "description": "A file or a directory in a volume of some provider the daemon\nknows, mounted into the agent's container over FUSE: which\nprovider, which of its volumes, where in it, and where it appears\nin the container. Which of the two it is, is which list of the\n[`Frame`](super::Frame) it is on.\n\n# Any provider's volume, the daemon between\n\nA volume is one provider's, and a container runs on one provider;\na FUSE mount is how a container reaches a volume that is not its\nown provider's. The daemon stands between: it holds the volume\nserved on its provider — the provider protocol's `volumes::fuse_serve`,\nwhich answers the nine asks a FUSE mount makes — and answers the\ncontainer's provider, which relays the mount's asks, by forwarding\neach ask to that FUSE serve as it is and each answer back. Every mount\nnames its own provider, so one agent's mounts may come from\nseveral; the daemon opens one FUSE serve per distinct provider and\nvolume for the agent's life. The provider named may be the one\nthe agent runs on. Nothing forbids it, though a\n[`VolumeMount`](super::VolumeMount) on the create's\n[`Provider`](super::Provider) reaches the same volume without the\nround trips.\n\nEvery one is mounted before the agent runs, as a filesystem the\ndaemon serves: the mount point is the file or the directory\nitself, made if absent with every missing parent directory made\ntoo, and the directory around it stays whatever the image or\nanother mount made it. Nothing copies the contents in or reads\nthem back, and nothing is buffered anywhere along the way: every\nstat, every read of a piece, every write of a piece, every\ntruncation, every change of mode, owner or times, every listing,\nremoval, rename and new directory in the container is one ask,\nanswered from the volume in place as it comes — so what the\ncontainer sees is the volume as it is, with the mode, owner and\ntimes the volume records, and what it writes lands in it as it is\nwritten. It is for the credential files vendor CLIs rewrite when\nthey refresh a login, kept in a volume of a provider that runs\nbeside the daemon.\n\n# The volume's mode\n\nA persistent volume changes in place. An ephemeral volume is\nserved on a layer of the FUSE serve's own: the container starts from\nthe volume as it is, its changes land in the layer, the layer holds\nat most the mount's [`overlay_disk`](Self::overlay_disk) bytes, and\nthe layer goes when the agent does. A read-only volume is served read-only\nto the container: every read, listing and stat goes through, and\nevery write, truncation, change of attributes, removal, rename and\nnew directory is refused by the volume's provider, the program\nseeing a read-only filesystem.\n\n# The volume is held for the run's life\n\nAs its provider holds a volume a container mounts: from the\nmoment the agent's container starts until its run ends — the\ncontainer stopped as unused, deleted, or gone with its provider —\nthe volume is served, and its provider refuses to examine, read,\nwrite, walk, resize or delete it meanwhile; between runs it is\nfree. Any number of the caller's agents may mount one ephemeral\nor read-only volume at once, beside any container of that\nprovider that mounts it; a persistent volume has at most one FUSE\nserve at a time and none beside a running container, and the\ndaemon's serve for this agent's run is that serve. A serve the\nprovider refuses at a start — no such volume, one held to itself,\na persistent one served or mounted by anyone — is the start's\nerror, kept in the agent's log; the create checks only that the\nprovider is one the daemon knows.\n\nA FILE mount is one regular file that can be read and overwritten\nin place — opened, truncated, written, closed — but never deleted\nor moved, and never replaced by a rename: the mount point is the\nfile itself, and the kernel refuses to unlink or rename a mount\npoint, so a program that saves by writing a temporary beside the\nfile and renaming it over the file fails at the rename. A\nDIRECTORY mount is for that program: a whole tree, whose every\nentry can be created, overwritten by either method, renamed and\ndeleted, and whose root alone is fixed.\n\n# A volume on another daemon\n\nA mount may name a volume that is no provider of this daemon's:\none on a remote daemon, named by [`daemon`](Self::daemon), this\ndaemon's record of it, and reached beyond it along\n[`route`](Self::route). The provider and the volume are then that\ndaemon's, named as that daemon names them. The rules:\n\n1. **One permission here.** Naming a remote daemon's volume takes\n   the daemons grant's `relay` over the record `daemon` names — the\n   one permission to use a remote daemon — and nothing else of this\n   daemon's: it knows nothing of that daemon's providers or\n   volumes, and judges none of them.\n2. **The rest is the other daemon's.** At the run's start the\n   daemon opens that daemon's\n   [`volumes::fuse_serve`](crate::daemon::endpoints::volumes::fuse_serve)\n   of the volume, as the account its record names, with `route` as\n   the request's [`relay`](crate::shared::relay::Relay), and answers\n   the container's asks from it. Whether that account may be\n   served the volume — its `fuse_serve` grant there — and every\n   `relay` along the route are each daemon's own to judge, as a\n   relayed request of any kind is judged. A serve refused is the\n   start's error.\n3. **Fixed at the create.** The record and the route are part of\n   the mount, and a mount is never changed, only added.\n4. **The record is in use.** A remote daemon's record a mount names\n   is not deleted while the agent or the tool that names it exists.\n\n# A serve that ends ends the run\n\nA mount is a promise that the container can read and write what it\nmounted. Where the mount's serve ends before the run does — the\nvolume's provider gone, or the connection to the volume's daemon\ngone, at any hop — the run is ended as failed, its reason\n`mount_lost`, for a volume of this daemon's and of another's alike.\n\nNothing here says a mount may not change: the daemon forwards\nevery mutation, the volume's provider allows what its volume\nallows, and the program in the container sees that provider's own\nrefusals.",
        "type": "object",
        "properties": {
          "daemon": {
            "description": "The remote daemon the volume is on, by the ID of this daemon's\nrecord of it — and so the account of ours it is reached as.\nAbsent, the volume is a provider's of this daemon's own. An ID\nno record has is the create's error; the caller must hold the\ndaemons grant's `relay` over the record.",
            "anyOf": [
              {
                "$ref": "#/$defs/DaemonId"
              },
              {
                "type": "null"
              }
            ]
          },
          "route": {
            "description": "The remote-daemon records the serve is relayed through beyond\n[`daemon`](Self::daemon), each by its ID on the daemon before\nit: the volume is on the last. Empty — the default — the volume\nis on `daemon`. Stated only with `daemon`: a route with no\ndaemon is the create's error.",
            "type": "array",
            "items": {
              "$ref": "#/$defs/DaemonId"
            }
          },
          "provider": {
            "description": "Which provider holds the volume: the same object the create's\n[`Provider`](super::Provider) names one by, and an agent's log\nnames one by — its `(issuer, subject)`. A provider the daemon\ndoes not accept by that identity is the create's error.\nFor a volume on another daemon, a provider of THAT daemon's,\nwhich this daemon does not check.",
            "$ref": "#/$defs/Peer"
          },
          "volume_name": {
            "description": "Which of that provider's volumes, by the name its listing gives\nit, as the daemon lists that provider's volumes. A name the\nprovider holds no volume by is the create's error. Naming it\ntakes the `mount` grant over it: see\n[`grant`](crate::daemon::grant). For a volume on another\ndaemon, neither is checked here: `relay` over the daemon's\nrecord is the grant, and the volume is that daemon's to find.",
            "type": "string"
          },
          "volume_relative_path": {
            "description": "Where in that volume, as path components from the volume's\nroot; empty is the volume itself. A file mount names a regular\nfile, a directory mount a directory, and either must exist\nwhen the agent is created; a path at which nothing is, or at\nwhich what is there is not of the kind its list says, is the\ncreate's error. No component is empty, `.` or `..`.",
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "volume_mode": {
            "description": "The mode the volume is meant to be in: `persistent`, it keeps\nwhat is written into it; `ephemeral`, every change is discarded\nafterwards, with the container or with the FUSE serve; `read_only`,\nnothing changes it. The mode is the volume's own, on its\nprovider — its listing reports it,\n[`volumes::create`](crate::provider::endpoints::volumes::create)\nstates it and\n[`volumes::edit`](crate::provider::endpoints::volumes::edit)\nchanges it; see [`Mode`] — and this states which mode this\nmount means the volume to have. The daemon sends it to the\nprovider with the mount, and a volume in another mode refuses\nthe run — or, for a mount served across providers, its FUSE serve —\nwhich is the agent's or tool's start error; nothing changes a\nvolume's mode but a `volumes edit`.",
            "$ref": "#/$defs/Mode"
          },
          "overlay_disk": {
            "description": "The most bytes the FUSE serve's own layer may hold, for an\nephemeral volume: present exactly when\n[`volume_mode`](Self::volume_mode) is `ephemeral`, absent\notherwise, and a mount that has it or lacks it the other way\nround is the create's error. The daemon carries it into the\n`overlay_disk` of the\n[`volumes::fuse_serve`](crate::provider::endpoints::volumes::fuse_serve)\nit opens for the mount, so it is that request's rule: the\nprovider sets the bytes aside for the agent's life and refuses\nthe FUSE serve when it cannot, and a change inside the container\nthat would take the layer past them fails.",
            "type": [
              "integer",
              "null"
            ],
            "format": "uint64",
            "minimum": 0
          },
          "container_path": {
            "description": "Where the mount appears inside the container, as path\ncomponents from the container's root, as\n[`container_path`](super::VolumeMount::container_path) is for\na volume on the create's provider.\n\nNo component is empty, `.` or `..`. The path is not the root,\nis no other mount's, and lies inside no other mount's — a\nvolume's or a FUSE one's — and no other mount's lies inside\nit.",
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "provider",
          "volume_name",
          "volume_relative_path",
          "volume_mode",
          "container_path"
        ]
      },
      "DaemonId": {
        "description": "A remote daemon's record, by the hash of what it reaches and as whom: base62, the shortest form.",
        "type": "string",
        "pattern": "^[0-9A-Za-z]{1,11}$"
      },
      "Mount": {
        "description": "A path of the agent container, mounted at a path of the tool\ncontainer over FUSE: source before destination, the order a mount\nreads in everywhere else. Which of the two it is — a file or a\ndirectory — is which of the [`Template`](super::Template)'s two\nagent lists it is on, `agent_fuse_file_mounts` or\n`agent_fuse_directory_mounts`. A mount of a provider's volume is\nanother thing, and is on the lists without `agent_`.\n\nThe caller serves the agent container's path live — a\n`containers::fuse_serve` of it, or of the directory holding a file —\nand makes the mount in the tool container as a FUSE mount answered\nfrom that FUSE serve, so every read, write, listing, removal, rename and\nnew directory the tool makes is one ask answered from the agent's\nown filesystem, where the agent sees it at once. Nothing is copied:\nthe two containers share the path for as long as both run.",
        "type": "object",
        "properties": {
          "agent_path": {
            "description": "Where it is in the agent container, as path components from the\nagent container's root — the shape every path in this crate\ntakes. No component is empty, `.` or `..`, and the path is not\nthe root: a file on the file list, a directory on the directory\nlist.",
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "tool_path": {
            "description": "Where it appears in the tool container, as path components from\nthe tool container's root, under the rules a\n[`Container`](crate::shared::containers::request::Container)\nstates for its mounts: not the root, no other mount's, inside\nno other mount's, and no other mount's inside it.",
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "agent_path",
          "tool_path"
        ]
      },
      "Expose": {
        "description": "One door of a tool, to be reached at a public URL: see\n[`expose`](super).\n\n```json\n{\"door\":\"frontend\"}\n{\"door\":\"api\",\"provider\":{\"issuer\":\"…\",\"subject\":\"…\"},\"path\":\"bot\"}\n```",
        "type": "object",
        "properties": {
          "door": {
            "description": "Which door. The image's document must state it: a door the\nimage does not declare is exposed, and every request to it is\ndeclined.",
            "$ref": "#/$defs/ExposeDoor"
          },
          "provider": {
            "description": "The provider that serves the URL, by its [`Identity`], as the\ndaemon knows it. Absent, the daemon chooses, by rule 2 of\n[`expose`](super). A provider the daemon has no record of is\nthe error of whatever names the entry.",
            "anyOf": [
              {
                "$ref": "#/$defs/Peer"
              },
              {
                "type": "null"
              }
            ]
          },
          "path": {
            "description": "The last part of the URL: one\n[`path::valid`](crate::provider::endpoints::expose::path::valid)\nstates, and any other is the error of whatever names the\nentry. Absent, the daemon derives it, by rule 3 of\n[`expose`](super).",
            "type": [
              "string",
              "null"
            ]
          }
        },
        "additionalProperties": false,
        "required": [
          "door"
        ]
      },
      "ExposeDoor": {
        "description": "One of a tool program's two doors. Snake case on the wire:\n`\"frontend\"`, `\"api\"`.",
        "oneOf": [
          {
            "description": "Its [frontend](crate::shared::containers::frontend), beneath\n`/frontend`.",
            "type": "string",
            "const": "frontend"
          },
          {
            "description": "Its [API](crate::shared::containers::api), beneath `/api`.",
            "type": "string",
            "const": "api"
          }
        ]
      }
    }
  },
  "memory": 536870912,
  "disk": 1073741824,
  "chat": {
    "prompt_modalities": {
      "image": false,
      "audio": false,
      "file": false
    }
  },
  "structured_decisions": false
}
---
# Hermes

An agent container running a Hermes agent: `hermes gateway` laid down
from the arguments and driven over its API.

Credentials: each is an argument, a member of the provider or the
toolset it authenticates, required wherever that provider or toolset
is chosen. A login that refreshes is given once, as `oauth`, and the
agent keeps the refreshed login in its `instance` database.
