# Independent MCP client proof

```json
{
  "client": "Official MCP Python SDK Client",
  "transport": "Streamable HTTP",
  "endpoint": "http://127.0.0.1:55199/mcp",
  "discovered_tools": [
    "search_jobs",
    "search_operations",
    "get_job_evidence",
    "search_dispatch_events",
    "search_robot_states",
    "list_shifts",
    "get_shift_summary",
    "search_kits",
    "get_kit_job_references",
    "compare_shifts",
    "open_investigation",
    "update_investigation",
    "search_investigations"
  ],
  "shift_discovery_result": {
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "northgate-moroop",
        "version": ""
      }
    },
    "content": [
      {
        "type": "text",
        "text": "{\n  \"shifts\": [\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"record_counts\": {\n        \"jobs\": 154,\n        \"operations\": 535,\n        \"dispatch_events\": 2145,\n        \"robot_state_raw\": 15389,\n        \"robot_state_cleaned\": 15038\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-27T16:00:02.940000Z\",\n        \"observed_end_utc\": \"2026-07-28T00:02:30.700000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_27_morning\",\n      \"record_counts\": {\n        \"jobs\": 154,\n        \"operations\": 536,\n        \"dispatch_events\": 2149,\n        \"robot_state_raw\": 15549,\n        \"robot_state_cleaned\": 15194\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-27T06:00:03.950000Z\",\n        \"observed_end_utc\": \"2026-07-27T14:07:32.240000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_28_evening\",\n      \"record_counts\": {\n        \"jobs\": 155,\n        \"operations\": 538,\n        \"dispatch_events\": 2159,\n        \"robot_state_raw\": 15566,\n        \"robot_state_cleaned\": 15252\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-28T16:00:02.900000Z\",\n        \"observed_end_utc\": \"2026-07-29T00:05:49.250000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_28_morning\",\n      \"record_counts\": {\n        \"jobs\": 156,\n        \"operations\": 540,\n        \"dispatch_events\": 2173,\n        \"robot_state_raw\": 15912,\n        \"robot_state_cleaned\": 15553\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-28T06:00:25Z\",\n        \"observed_end_utc\": \"2026-07-28T14:15:50.320000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_29_evening\",\n      \"record_counts\": {\n        \"jobs\": 155,\n        \"operations\": 539,\n        \"dispatch_events\": 2167,\n        \"robot_state_raw\": 15491,\n        \"robot_state_cleaned\": 15168\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-29T16:00:03.850000Z\",\n        \"observed_end_utc\": \"2026-07-30T00:05:57.350000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_29_morning\",\n      \"record_counts\": {\n        \"jobs\": 155,\n        \"operations\": 541,\n        \"dispatch_events\": 2170,\n        \"robot_state_raw\": 15546,\n        \"robot_state_cleaned\": 15182\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-29T06:00:04.600000Z\",\n        \"observed_end_utc\": \"2026-07-29T14:01:59.220000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_30_morning\",\n      \"record_counts\": {\n        \"jobs\": 148,\n        \"operations\": 520,\n        \"dispatch_events\": 2103,\n        \"robot_state_raw\": 15053,\n        \"robot_state_cleaned\": 14711\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-30T06:00:14.680000Z\",\n        \"observed_end_utc\": \"2026-07-30T14:08:59.390000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_31_evening\",\n      \"record_counts\": {\n        \"jobs\": 153,\n        \"operations\": 533,\n        \"dispatch_events\": 2137,\n        \"robot_state_raw\": 15931,\n        \"robot_state_cleaned\": 15694\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-31T16:00:04.660000Z\",\n        \"observed_end_utc\": \"2026-08-01T00:09:55.800000Z\"\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_31_morning\",\n      \"record_counts\": {\n        \"jobs\": 152,\n        \"operations\": 533,\n        \"dispatch_events\": 2149,\n        \"robot_state_raw\": 15949,\n        \"robot_state_cleaned\": 15635\n      },\n      \"observed_window\": {\n        \"observed_start_utc\": \"2026-07-31T06:00:08.150000Z\",\n        \"observed_end_utc\": \"2026-07-31T14:01:56.300000Z\"\n      }\n    }\n  ],\n  \"time_basis\": \"UTC\",\n  \"window_note\": \"Bounds are the earliest/latest recorded created_at timestamps across operational tables, not scheduled shift boundaries.\"\n}"
      }
    ],
    "structuredContent": {
      "shifts": [
        {
          "shift_id": "2026_07_27_evening",
          "record_counts": {
            "jobs": 154,
            "operations": 535,
            "dispatch_events": 2145,
            "robot_state_raw": 15389,
            "robot_state_cleaned": 15038
          },
          "observed_window": {
            "observed_start_utc": "2026-07-27T16:00:02.940000Z",
            "observed_end_utc": "2026-07-28T00:02:30.700000Z"
          }
        },
        {
          "shift_id": "2026_07_27_morning",
          "record_counts": {
            "jobs": 154,
            "operations": 536,
            "dispatch_events": 2149,
            "robot_state_raw": 15549,
            "robot_state_cleaned": 15194
          },
          "observed_window": {
            "observed_start_utc": "2026-07-27T06:00:03.950000Z",
            "observed_end_utc": "2026-07-27T14:07:32.240000Z"
          }
        },
        {
          "shift_id": "2026_07_28_evening",
          "record_counts": {
            "jobs": 155,
            "operations": 538,
            "dispatch_events": 2159,
            "robot_state_raw": 15566,
            "robot_state_cleaned": 15252
          },
          "observed_window": {
            "observed_start_utc": "2026-07-28T16:00:02.900000Z",
            "observed_end_utc": "2026-07-29T00:05:49.250000Z"
          }
        },
        {
          "shift_id": "2026_07_28_morning",
          "record_counts": {
            "jobs": 156,
            "operations": 540,
            "dispatch_events": 2173,
            "robot_state_raw": 15912,
            "robot_state_cleaned": 15553
          },
          "observed_window": {
            "observed_start_utc": "2026-07-28T06:00:25Z",
            "observed_end_utc": "2026-07-28T14:15:50.320000Z"
          }
        },
        {
          "shift_id": "2026_07_29_evening",
          "record_counts": {
            "jobs": 155,
            "operations": 539,
            "dispatch_events": 2167,
            "robot_state_raw": 15491,
            "robot_state_cleaned": 15168
          },
          "observed_window": {
            "observed_start_utc": "2026-07-29T16:00:03.850000Z",
            "observed_end_utc": "2026-07-30T00:05:57.350000Z"
          }
        },
        {
          "shift_id": "2026_07_29_morning",
          "record_counts": {
            "jobs": 155,
            "operations": 541,
            "dispatch_events": 2170,
            "robot_state_raw": 15546,
            "robot_state_cleaned": 15182
          },
          "observed_window": {
            "observed_start_utc": "2026-07-29T06:00:04.600000Z",
            "observed_end_utc": "2026-07-29T14:01:59.220000Z"
          }
        },
        {
          "shift_id": "2026_07_30_morning",
          "record_counts": {
            "jobs": 148,
            "operations": 520,
            "dispatch_events": 2103,
            "robot_state_raw": 15053,
            "robot_state_cleaned": 14711
          },
          "observed_window": {
            "observed_start_utc": "2026-07-30T06:00:14.680000Z",
            "observed_end_utc": "2026-07-30T14:08:59.390000Z"
          }
        },
        {
          "shift_id": "2026_07_31_evening",
          "record_counts": {
            "jobs": 153,
            "operations": 533,
            "dispatch_events": 2137,
            "robot_state_raw": 15931,
            "robot_state_cleaned": 15694
          },
          "observed_window": {
            "observed_start_utc": "2026-07-31T16:00:04.660000Z",
            "observed_end_utc": "2026-08-01T00:09:55.800000Z"
          }
        },
        {
          "shift_id": "2026_07_31_morning",
          "record_counts": {
            "jobs": 152,
            "operations": 533,
            "dispatch_events": 2149,
            "robot_state_raw": 15949,
            "robot_state_cleaned": 15635
          },
          "observed_window": {
            "observed_start_utc": "2026-07-31T06:00:08.150000Z",
            "observed_end_utc": "2026-07-31T14:01:56.300000Z"
          }
        }
      ],
      "time_basis": "UTC",
      "window_note": "Bounds are the earliest/latest recorded created_at timestamps across operational tables, not scheduled shift boundaries."
    },
    "isError": false,
    "resultType": "complete"
  },
  "call": "get_shift_summary(shift_id='2026_07_27_evening')",
  "result": {
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "northgate-moroop",
        "version": ""
      }
    },
    "content": [
      {
        "type": "text",
        "text": "{\n  \"found\": true,\n  \"shift_id\": \"2026_07_27_evening\",\n  \"record_counts\": {\n    \"jobs\": 154,\n    \"operations\": 535,\n    \"dispatch_events\": 2145,\n    \"robot_state_cleaned\": 15038\n  },\n  \"job_outcomes\": [\n    {\n      \"value\": \"SUCCESS\",\n      \"count\": 153\n    },\n    {\n      \"value\": \"FAILURE\",\n      \"count\": 1\n    }\n  ],\n  \"job_states\": [\n    {\n      \"value\": \"COMPLETED\",\n      \"count\": 154\n    }\n  ],\n  \"operation_outcomes\": [\n    {\n      \"value\": \"SUCCESS\",\n      \"count\": 534\n    },\n    {\n      \"value\": \"FAILURE\",\n      \"count\": 1\n    }\n  ],\n  \"operation_states\": [\n    {\n      \"value\": \"COMPLETED\",\n      \"count\": 535\n    }\n  ],\n  \"dispatch_event_types\": [\n    {\n      \"value\": \"operation_start_requested\",\n      \"count\": 537\n    },\n    {\n      \"value\": \"operation_added\",\n      \"count\": 535\n    },\n    {\n      \"value\": \"operation_started\",\n      \"count\": 535\n    },\n    {\n      \"value\": \"operation_completed\",\n      \"count\": 534\n    },\n    {\n      \"value\": \"operation_start_denied\",\n      \"count\": 2\n    },\n    {\n      \"value\": \"operation_dispatcher_resumed\",\n      \"count\": 1\n    },\n    {\n      \"value\": \"operation_failed\",\n      \"count\": 1\n    }\n  ],\n  \"robot_states\": [\n    {\n      \"value\": \"Navigating\",\n      \"count\": 13353\n    },\n    {\n      \"value\": \"Idle\",\n      \"count\": 1685\n    }\n  ],\n  \"robot_stuck_reasons\": [\n    {\n      \"value\": \"None\",\n      \"count\": 15035\n    },\n    {\n      \"value\": \"ObstacleInTheWay\",\n      \"count\": 3\n    }\n  ],\n  \"telemetry_window_utc\": {\n    \"observed_start_utc\": \"2026-07-27T16:00:11.790000Z\",\n    \"observed_end_utc\": \"2026-07-28T00:02:30.450000Z\"\n  }\n}"
      }
    ],
    "structuredContent": {
      "found": true,
      "shift_id": "2026_07_27_evening",
      "record_counts": {
        "jobs": 154,
        "operations": 535,
        "dispatch_events": 2145,
        "robot_state_cleaned": 15038
      },
      "job_outcomes": [
        {
          "value": "SUCCESS",
          "count": 153
        },
        {
          "value": "FAILURE",
          "count": 1
        }
      ],
      "job_states": [
        {
          "value": "COMPLETED",
          "count": 154
        }
      ],
      "operation_outcomes": [
        {
          "value": "SUCCESS",
          "count": 534
        },
        {
          "value": "FAILURE",
          "count": 1
        }
      ],
      "operation_states": [
        {
          "value": "COMPLETED",
          "count": 535
        }
      ],
      "dispatch_event_types": [
        {
          "value": "operation_start_requested",
          "count": 537
        },
        {
          "value": "operation_added",
          "count": 535
        },
        {
          "value": "operation_started",
          "count": 535
        },
        {
          "value": "operation_completed",
          "count": 534
        },
        {
          "value": "operation_start_denied",
          "count": 2
        },
        {
          "value": "operation_dispatcher_resumed",
          "count": 1
        },
        {
          "value": "operation_failed",
          "count": 1
        }
      ],
      "robot_states": [
        {
          "value": "Navigating",
          "count": 13353
        },
        {
          "value": "Idle",
          "count": 1685
        }
      ],
      "robot_stuck_reasons": [
        {
          "value": "None",
          "count": 15035
        },
        {
          "value": "ObstacleInTheWay",
          "count": 3
        }
      ],
      "telemetry_window_utc": {
        "observed_start_utc": "2026-07-27T16:00:11.790000Z",
        "observed_end_utc": "2026-07-28T00:02:30.450000Z"
      }
    },
    "isError": false,
    "resultType": "complete"
  },
  "linked_job_evidence_result": {
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "northgate-moroop",
        "version": ""
      }
    },
    "content": [
      {
        "type": "text",
        "text": "{\n  \"found\": true,\n  \"shift_id\": \"2026_07_27_evening\",\n  \"job_id\": \"1f686cec-b37a-4ce0-b833-bfa9bf558291\",\n  \"job\": {\n    \"shift_id\": \"2026_07_27_evening\",\n    \"id\": \"1f686cec-b37a-4ce0-b833-bfa9bf558291\",\n    \"created_at\": \"2026-07-27T19:03:15.130000Z\",\n    \"state\": \"COMPLETED\",\n    \"outcome\": \"FAILURE\",\n    \"termination_reason\": \"NONE\",\n    \"release_date\": \"2026-07-27T19:03:15.130000Z\",\n    \"start_time\": \"2026-07-27T19:03:16.100000Z\",\n    \"due_date\": \"2026-07-27T19:07:54.550000Z\",\n    \"finish_time\": \"2026-07-27T19:10:04.370000Z\",\n    \"payload\": {\n      \"kit_id\": \"K014\",\n      \"job_type\": \"kit supply\"\n    }\n  },\n  \"operations\": [\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"c04cd0ca-89e6-4837-ac8e-99469e07f4a4\",\n      \"created_at\": \"2026-07-27T19:03:15.160000Z\",\n      \"job_id\": \"1f686cec-b37a-4ce0-b833-bfa9bf558291\",\n      \"priority\": 0,\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"termination_reason\": \"NONE\",\n      \"retry_count\": 0,\n      \"start_time\": \"2026-07-27T19:03:16.070000Z\",\n      \"finish_time\": \"2026-07-27T19:03:25.270000Z\",\n      \"payload\": {\n        \"goal\": \"warehouse\"\n      },\n      \"dependencies\": []\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"26515ac5-cdb6-4001-aca2-5ecc89466bdf\",\n      \"created_at\": \"2026-07-27T19:03:15.200000Z\",\n      \"job_id\": \"1f686cec-b37a-4ce0-b833-bfa9bf558291\",\n      \"priority\": 0,\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"FAILURE\",\n      \"termination_reason\": \"TIMEOUT\",\n      \"retry_count\": 0,\n      \"start_time\": \"2026-07-27T19:03:26.190000Z\",\n      \"finish_time\": \"2026-07-27T19:08:26.290000Z\",\n      \"payload\": {\n        \"goal\": \"kitting\"\n      },\n      \"dependencies\": [\n        {\n          \"id\": \"5007e401-3e97-43c6-a506-2f39e2cc0887\",\n          \"created_at\": \"2026-07-27T19:03:15.203908Z\",\n          \"dependency_type\": \"FINISH_TO_START\",\n          \"depends_on_operation_id\": \"c04cd0ca-89e6-4837-ac8e-99469e07f4a4\"\n        }\n      ]\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"ebea3c66-9972-44e0-81b2-2dbe863ef818\",\n      \"created_at\": \"2026-07-27T19:03:15.260000Z\",\n      \"job_id\": \"1f686cec-b37a-4ce0-b833-bfa9bf558291\",\n      \"priority\": 0,\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"termination_reason\": \"NONE\",\n      \"retry_count\": 0,\n      \"start_time\": \"2026-07-27T19:08:27.220000Z\",\n      \"finish_time\": \"2026-07-27T19:09:16.680000Z\",\n      \"payload\": {\n        \"goal\": \"assembly\"\n      },\n      \"dependencies\": [\n        {\n          \"id\": \"33d350d7-bfb8-4230-b8bc-0f31b9d1ae61\",\n          \"created_at\": \"2026-07-27T19:03:15.262141Z\",\n          \"dependency_type\": \"FINISH_TO_START\",\n          \"depends_on_operation_id\": \"26515ac5-cdb6-4001-aca2-5ecc89466bdf\"\n        }\n      ]\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"a97c0ddc-3ef5-4e15-8716-1909f1debc4f\",\n      \"created_at\": \"2026-07-27T19:03:15.280000Z\",\n      \"job_id\": \"1f686cec-b37a-4ce0-b833-bfa9bf558291\",\n      \"priority\": 0,\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"termination_reason\": \"NONE\",\n      \"retry_count\": 0,\n      \"start_time\": \"2026-07-27T19:09:17.580000Z\",\n      \"finish_time\": \"2026-07-27T19:10:04.340000Z\",\n      \"payload\": {\n        \"goal\": \"warehouse\"\n      },\n      \"dependencies\": [\n        {\n          \"id\": \"61a5a11e-9b59-4ca5-adb6-112a8350828d\",\n          \"created_at\": \"2026-07-27T19:03:15.287218Z\",\n          \"dependency_type\": \"FINISH_TO_START\",\n          \"depends_on_operation_id\": \"ebea3c66-9972-44e0-81b2-2dbe863ef818\"\n        }\n      ]\n    }\n  ],\n  \"dispatch_events\": [\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"54825fe4-685f-4c0a-8119-c833597ef4a2\",\n      \"created_at\": \"2026-07-27T19:03:15.160000Z\",\n      \"event_type\": \"operation_added\",\n      \"operation_id\": \"c04cd0ca-89e6-4837-ac8e-99469e07f4a4\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"a07f700e-1d8d-4dff-afa2-f07179d389f2\",\n      \"created_at\": \"2026-07-27T19:03:15.190000Z\",\n      \"event_type\": \"operation_start_requested\",\n      \"operation_id\": \"c04cd0ca-89e6-4837-ac8e-99469e07f4a4\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"e3a9d6a4-645e-4212-965c-57e6215d8b69\",\n      \"created_at\": \"2026-07-27T19:03:15.200000Z\",\n      \"event_type\": \"operation_added\",\n      \"operation_id\": \"26515ac5-cdb6-4001-aca2-5ecc89466bdf\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"4918f0bb-4bd5-4d08-ae60-a4333fa4abbd\",\n      \"created_at\": \"2026-07-27T19:03:15.260000Z\",\n      \"event_type\": \"operation_added\",\n      \"operation_id\": \"ebea3c66-9972-44e0-81b2-2dbe863ef818\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"5143937f-19ef-4650-95c4-67857b38d0ef\",\n      \"created_at\": \"2026-07-27T19:03:15.280000Z\",\n      \"event_type\": \"operation_added\",\n      \"operation_id\": \"a97c0ddc-3ef5-4e15-8716-1909f1debc4f\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"ab1bacc2-4357-4615-97fe-3a35eb5c3f5c\",\n      \"created_at\": \"2026-07-27T19:03:16.070000Z\",\n      \"event_type\": \"operation_started\",\n      \"operation_id\": \"c04cd0ca-89e6-4837-ac8e-99469e07f4a4\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"RUNNING\",\n          \"old_value\": \"QUEUED\"\n        },\n        {\n          \"field\": \"start_time\",\n          \"new_value\": \"2026-07-27T19:03:16.078190Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"d1651462-6331-4c7d-95d7-2d30e35a6971\",\n      \"created_at\": \"2026-07-27T19:03:25.270000Z\",\n      \"event_type\": \"operation_completed\",\n      \"operation_id\": \"c04cd0ca-89e6-4837-ac8e-99469e07f4a4\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"COMPLETED\",\n          \"old_value\": \"RUNNING\"\n        },\n        {\n          \"field\": \"outcome\",\n          \"new_value\": \"SUCCESS\",\n          \"old_value\": \"NONE\"\n        },\n        {\n          \"field\": \"finish_time\",\n          \"new_value\": \"2026-07-27T19:03:25.272129Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"52be000f-8d5e-4278-aa2d-134abbc30a32\",\n      \"created_at\": \"2026-07-27T19:03:25.300000Z\",\n      \"event_type\": \"operation_start_requested\",\n      \"operation_id\": \"26515ac5-cdb6-4001-aca2-5ecc89466bdf\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"be1483c7-1251-4789-8ed3-3f2bb346123e\",\n      \"created_at\": \"2026-07-27T19:03:26.190000Z\",\n      \"event_type\": \"operation_started\",\n      \"operation_id\": \"26515ac5-cdb6-4001-aca2-5ecc89466bdf\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"RUNNING\",\n          \"old_value\": \"QUEUED\"\n        },\n        {\n          \"field\": \"start_time\",\n          \"new_value\": \"2026-07-27T19:03:26.191502Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"800f9074-9985-483a-82e5-38bf05bb6dfa\",\n      \"created_at\": \"2026-07-27T19:08:26.300000Z\",\n      \"event_type\": \"operation_failed\",\n      \"operation_id\": \"26515ac5-cdb6-4001-aca2-5ecc89466bdf\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"COMPLETED\",\n          \"old_value\": \"RUNNING\"\n        },\n        {\n          \"field\": \"outcome\",\n          \"new_value\": \"FAILURE\",\n          \"old_value\": \"NONE\"\n        },\n        {\n          \"field\": \"termination_reason\",\n          \"new_value\": \"TIMEOUT\",\n          \"old_value\": \"NONE\"\n        },\n        {\n          \"field\": \"finish_time\",\n          \"new_value\": \"2026-07-27T19:08:26.299820Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {\n        \"elapsed_time\": 300.105959470995,\n        \"timeout_seconds\": 300\n      }\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"8ab5ad61-9471-4101-ac5e-abec6f971578\",\n      \"created_at\": \"2026-07-27T19:08:26.330000Z\",\n      \"event_type\": \"operation_start_requested\",\n      \"operation_id\": \"ebea3c66-9972-44e0-81b2-2dbe863ef818\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"349900c3-a047-4a34-9772-8a8f6c7188d1\",\n      \"created_at\": \"2026-07-27T19:08:27.220000Z\",\n      \"event_type\": \"operation_started\",\n      \"operation_id\": \"ebea3c66-9972-44e0-81b2-2dbe863ef818\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"RUNNING\",\n          \"old_value\": \"QUEUED\"\n        },\n        {\n          \"field\": \"start_time\",\n          \"new_value\": \"2026-07-27T19:08:27.222160Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"10e2d2c7-4a15-4efe-9932-121b85e514ae\",\n      \"created_at\": \"2026-07-27T19:09:16.680000Z\",\n      \"event_type\": \"operation_completed\",\n      \"operation_id\": \"ebea3c66-9972-44e0-81b2-2dbe863ef818\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"COMPLETED\",\n          \"old_value\": \"RUNNING\"\n        },\n        {\n          \"field\": \"outcome\",\n          \"new_value\": \"SUCCESS\",\n          \"old_value\": \"NONE\"\n        },\n        {\n          \"field\": \"finish_time\",\n          \"new_value\": \"2026-07-27T19:09:16.687622Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"de2a52c5-2ab7-4e48-a6f5-95fa644038ed\",\n      \"created_at\": \"2026-07-27T19:09:16.730000Z\",\n      \"event_type\": \"operation_start_requested\",\n      \"operation_id\": \"a97c0ddc-3ef5-4e15-8716-1909f1debc4f\",\n      \"changes\": [],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"18cdf3ca-edcd-46b4-b953-717e94a06b7c\",\n      \"created_at\": \"2026-07-27T19:09:17.580000Z\",\n      \"event_type\": \"operation_started\",\n      \"operation_id\": \"a97c0ddc-3ef5-4e15-8716-1909f1debc4f\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"RUNNING\",\n          \"old_value\": \"QUEUED\"\n        },\n        {\n          \"field\": \"start_time\",\n          \"new_value\": \"2026-07-27T19:09:17.587824Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {}\n    },\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"id\": \"a653c0de-c495-4abc-a3e0-b039d57ccbc2\",\n      \"created_at\": \"2026-07-27T19:10:04.350000Z\",\n      \"event_type\": \"operation_completed\",\n      \"operation_id\": \"a97c0ddc-3ef5-4e15-8716-1909f1debc4f\",\n      \"changes\": [\n        {\n          \"field\": \"state\",\n          \"new_value\": \"COMPLETED\",\n          \"old_value\": \"RUNNING\"\n        },\n        {\n          \"field\": \"outcome\",\n          \"new_value\": \"SUCCESS\",\n          \"old_value\": \"NONE\"\n        },\n        {\n          \"field\": \"finish_time\",\n          \"new_value\": \"2026-07-27T19:10:04.349864Z\",\n          \"old_value\": null\n        }\n      ],\n      \"meta_data\": {}\n    }\n  ],\n  \"event_limit\": 100,\n  \"events_truncated\": false\n}"
      }
    ],
    "structuredContent": {
      "found": true,
      "shift_id": "2026_07_27_evening",
      "job_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
      "job": {
        "shift_id": "2026_07_27_evening",
        "id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
        "created_at": "2026-07-27T19:03:15.130000Z",
        "state": "COMPLETED",
        "outcome": "FAILURE",
        "termination_reason": "NONE",
        "release_date": "2026-07-27T19:03:15.130000Z",
        "start_time": "2026-07-27T19:03:16.100000Z",
        "due_date": "2026-07-27T19:07:54.550000Z",
        "finish_time": "2026-07-27T19:10:04.370000Z",
        "payload": {
          "kit_id": "K014",
          "job_type": "kit supply"
        }
      },
      "operations": [
        {
          "shift_id": "2026_07_27_evening",
          "id": "c04cd0ca-89e6-4837-ac8e-99469e07f4a4",
          "created_at": "2026-07-27T19:03:15.160000Z",
          "job_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
          "priority": 0,
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "termination_reason": "NONE",
          "retry_count": 0,
          "start_time": "2026-07-27T19:03:16.070000Z",
          "finish_time": "2026-07-27T19:03:25.270000Z",
          "payload": {
            "goal": "warehouse"
          },
          "dependencies": []
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "26515ac5-cdb6-4001-aca2-5ecc89466bdf",
          "created_at": "2026-07-27T19:03:15.200000Z",
          "job_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
          "priority": 0,
          "state": "COMPLETED",
          "outcome": "FAILURE",
          "termination_reason": "TIMEOUT",
          "retry_count": 0,
          "start_time": "2026-07-27T19:03:26.190000Z",
          "finish_time": "2026-07-27T19:08:26.290000Z",
          "payload": {
            "goal": "kitting"
          },
          "dependencies": [
            {
              "id": "5007e401-3e97-43c6-a506-2f39e2cc0887",
              "created_at": "2026-07-27T19:03:15.203908Z",
              "dependency_type": "FINISH_TO_START",
              "depends_on_operation_id": "c04cd0ca-89e6-4837-ac8e-99469e07f4a4"
            }
          ]
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "ebea3c66-9972-44e0-81b2-2dbe863ef818",
          "created_at": "2026-07-27T19:03:15.260000Z",
          "job_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
          "priority": 0,
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "termination_reason": "NONE",
          "retry_count": 0,
          "start_time": "2026-07-27T19:08:27.220000Z",
          "finish_time": "2026-07-27T19:09:16.680000Z",
          "payload": {
            "goal": "assembly"
          },
          "dependencies": [
            {
              "id": "33d350d7-bfb8-4230-b8bc-0f31b9d1ae61",
              "created_at": "2026-07-27T19:03:15.262141Z",
              "dependency_type": "FINISH_TO_START",
              "depends_on_operation_id": "26515ac5-cdb6-4001-aca2-5ecc89466bdf"
            }
          ]
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "a97c0ddc-3ef5-4e15-8716-1909f1debc4f",
          "created_at": "2026-07-27T19:03:15.280000Z",
          "job_id": "1f686cec-b37a-4ce0-b833-bfa9bf558291",
          "priority": 0,
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "termination_reason": "NONE",
          "retry_count": 0,
          "start_time": "2026-07-27T19:09:17.580000Z",
          "finish_time": "2026-07-27T19:10:04.340000Z",
          "payload": {
            "goal": "warehouse"
          },
          "dependencies": [
            {
              "id": "61a5a11e-9b59-4ca5-adb6-112a8350828d",
              "created_at": "2026-07-27T19:03:15.287218Z",
              "dependency_type": "FINISH_TO_START",
              "depends_on_operation_id": "ebea3c66-9972-44e0-81b2-2dbe863ef818"
            }
          ]
        }
      ],
      "dispatch_events": [
        {
          "shift_id": "2026_07_27_evening",
          "id": "54825fe4-685f-4c0a-8119-c833597ef4a2",
          "created_at": "2026-07-27T19:03:15.160000Z",
          "event_type": "operation_added",
          "operation_id": "c04cd0ca-89e6-4837-ac8e-99469e07f4a4",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "a07f700e-1d8d-4dff-afa2-f07179d389f2",
          "created_at": "2026-07-27T19:03:15.190000Z",
          "event_type": "operation_start_requested",
          "operation_id": "c04cd0ca-89e6-4837-ac8e-99469e07f4a4",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "e3a9d6a4-645e-4212-965c-57e6215d8b69",
          "created_at": "2026-07-27T19:03:15.200000Z",
          "event_type": "operation_added",
          "operation_id": "26515ac5-cdb6-4001-aca2-5ecc89466bdf",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "4918f0bb-4bd5-4d08-ae60-a4333fa4abbd",
          "created_at": "2026-07-27T19:03:15.260000Z",
          "event_type": "operation_added",
          "operation_id": "ebea3c66-9972-44e0-81b2-2dbe863ef818",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "5143937f-19ef-4650-95c4-67857b38d0ef",
          "created_at": "2026-07-27T19:03:15.280000Z",
          "event_type": "operation_added",
          "operation_id": "a97c0ddc-3ef5-4e15-8716-1909f1debc4f",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "ab1bacc2-4357-4615-97fe-3a35eb5c3f5c",
          "created_at": "2026-07-27T19:03:16.070000Z",
          "event_type": "operation_started",
          "operation_id": "c04cd0ca-89e6-4837-ac8e-99469e07f4a4",
          "changes": [
            {
              "field": "state",
              "new_value": "RUNNING",
              "old_value": "QUEUED"
            },
            {
              "field": "start_time",
              "new_value": "2026-07-27T19:03:16.078190Z",
              "old_value": null
            }
          ],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "d1651462-6331-4c7d-95d7-2d30e35a6971",
          "created_at": "2026-07-27T19:03:25.270000Z",
          "event_type": "operation_completed",
          "operation_id": "c04cd0ca-89e6-4837-ac8e-99469e07f4a4",
          "changes": [
            {
              "field": "state",
              "new_value": "COMPLETED",
              "old_value": "RUNNING"
            },
            {
              "field": "outcome",
              "new_value": "SUCCESS",
              "old_value": "NONE"
            },
            {
              "field": "finish_time",
              "new_value": "2026-07-27T19:03:25.272129Z",
              "old_value": null
            }
          ],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "52be000f-8d5e-4278-aa2d-134abbc30a32",
          "created_at": "2026-07-27T19:03:25.300000Z",
          "event_type": "operation_start_requested",
          "operation_id": "26515ac5-cdb6-4001-aca2-5ecc89466bdf",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "be1483c7-1251-4789-8ed3-3f2bb346123e",
          "created_at": "2026-07-27T19:03:26.190000Z",
          "event_type": "operation_started",
          "operation_id": "26515ac5-cdb6-4001-aca2-5ecc89466bdf",
          "changes": [
            {
              "field": "state",
              "new_value": "RUNNING",
              "old_value": "QUEUED"
            },
            {
              "field": "start_time",
              "new_value": "2026-07-27T19:03:26.191502Z",
              "old_value": null
            }
          ],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "800f9074-9985-483a-82e5-38bf05bb6dfa",
          "created_at": "2026-07-27T19:08:26.300000Z",
          "event_type": "operation_failed",
          "operation_id": "26515ac5-cdb6-4001-aca2-5ecc89466bdf",
          "changes": [
            {
              "field": "state",
              "new_value": "COMPLETED",
              "old_value": "RUNNING"
            },
            {
              "field": "outcome",
              "new_value": "FAILURE",
              "old_value": "NONE"
            },
            {
              "field": "termination_reason",
              "new_value": "TIMEOUT",
              "old_value": "NONE"
            },
            {
              "field": "finish_time",
              "new_value": "2026-07-27T19:08:26.299820Z",
              "old_value": null
            }
          ],
          "meta_data": {
            "elapsed_time": 300.105959470995,
            "timeout_seconds": 300
          }
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "8ab5ad61-9471-4101-ac5e-abec6f971578",
          "created_at": "2026-07-27T19:08:26.330000Z",
          "event_type": "operation_start_requested",
          "operation_id": "ebea3c66-9972-44e0-81b2-2dbe863ef818",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "349900c3-a047-4a34-9772-8a8f6c7188d1",
          "created_at": "2026-07-27T19:08:27.220000Z",
          "event_type": "operation_started",
          "operation_id": "ebea3c66-9972-44e0-81b2-2dbe863ef818",
          "changes": [
            {
              "field": "state",
              "new_value": "RUNNING",
              "old_value": "QUEUED"
            },
            {
              "field": "start_time",
              "new_value": "2026-07-27T19:08:27.222160Z",
              "old_value": null
            }
          ],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "10e2d2c7-4a15-4efe-9932-121b85e514ae",
          "created_at": "2026-07-27T19:09:16.680000Z",
          "event_type": "operation_completed",
          "operation_id": "ebea3c66-9972-44e0-81b2-2dbe863ef818",
          "changes": [
            {
              "field": "state",
              "new_value": "COMPLETED",
              "old_value": "RUNNING"
            },
            {
              "field": "outcome",
              "new_value": "SUCCESS",
              "old_value": "NONE"
            },
            {
              "field": "finish_time",
              "new_value": "2026-07-27T19:09:16.687622Z",
              "old_value": null
            }
          ],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "de2a52c5-2ab7-4e48-a6f5-95fa644038ed",
          "created_at": "2026-07-27T19:09:16.730000Z",
          "event_type": "operation_start_requested",
          "operation_id": "a97c0ddc-3ef5-4e15-8716-1909f1debc4f",
          "changes": [],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "18cdf3ca-edcd-46b4-b953-717e94a06b7c",
          "created_at": "2026-07-27T19:09:17.580000Z",
          "event_type": "operation_started",
          "operation_id": "a97c0ddc-3ef5-4e15-8716-1909f1debc4f",
          "changes": [
            {
              "field": "state",
              "new_value": "RUNNING",
              "old_value": "QUEUED"
            },
            {
              "field": "start_time",
              "new_value": "2026-07-27T19:09:17.587824Z",
              "old_value": null
            }
          ],
          "meta_data": {}
        },
        {
          "shift_id": "2026_07_27_evening",
          "id": "a653c0de-c495-4abc-a3e0-b039d57ccbc2",
          "created_at": "2026-07-27T19:10:04.350000Z",
          "event_type": "operation_completed",
          "operation_id": "a97c0ddc-3ef5-4e15-8716-1909f1debc4f",
          "changes": [
            {
              "field": "state",
              "new_value": "COMPLETED",
              "old_value": "RUNNING"
            },
            {
              "field": "outcome",
              "new_value": "SUCCESS",
              "old_value": "NONE"
            },
            {
              "field": "finish_time",
              "new_value": "2026-07-27T19:10:04.349864Z",
              "old_value": null
            }
          ],
          "meta_data": {}
        }
      ],
      "event_limit": 100,
      "events_truncated": false
    },
    "isError": false,
    "resultType": "complete"
  },
  "kit_search_result": {
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "northgate-moroop",
        "version": ""
      }
    },
    "content": [
      {
        "type": "text",
        "text": "{\n  \"items\": [\n    {\n      \"kit_id\": \"K001\",\n      \"color\": \"red\",\n      \"size\": \"large\",\n      \"quantity\": 1\n    }\n  ],\n  \"page\": {\n    \"limit\": 1,\n    \"offset\": 0,\n    \"total\": 88,\n    \"has_more\": true\n  }\n}"
      }
    ],
    "structuredContent": {
      "items": [
        {
          "kit_id": "K001",
          "color": "red",
          "size": "large",
          "quantity": 1
        }
      ],
      "page": {
        "limit": 1,
        "offset": 0,
        "total": 88,
        "has_more": true
      }
    },
    "isError": false,
    "resultType": "complete"
  },
  "kit_usage_result": {
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "northgate-moroop",
        "version": ""
      }
    },
    "content": [
      {
        "type": "text",
        "text": "{\n  \"found\": true,\n  \"kit_id\": \"K001\",\n  \"inventory\": [\n    {\n      \"kit_id\": \"K001\",\n      \"color\": \"red\",\n      \"size\": \"large\",\n      \"quantity\": 1\n    },\n    {\n      \"kit_id\": \"K001\",\n      \"color\": \"red\",\n      \"size\": \"small\",\n      \"quantity\": 1\n    },\n    {\n      \"kit_id\": \"K001\",\n      \"color\": \"yellow\",\n      \"size\": \"large\",\n      \"quantity\": 1\n    },\n    {\n      \"kit_id\": \"K001\",\n      \"color\": \"yellow\",\n      \"size\": \"small\",\n      \"quantity\": 1\n    }\n  ],\n  \"job_references\": [\n    {\n      \"shift_id\": \"2026_07_27_evening\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 4\n    },\n    {\n      \"shift_id\": \"2026_07_27_morning\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 5\n    },\n    {\n      \"shift_id\": \"2026_07_28_evening\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 2\n    },\n    {\n      \"shift_id\": \"2026_07_28_morning\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 3\n    },\n    {\n      \"shift_id\": \"2026_07_29_evening\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 3\n    },\n    {\n      \"shift_id\": \"2026_07_29_morning\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 3\n    },\n    {\n      \"shift_id\": \"2026_07_30_morning\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"FAILURE\",\n      \"job_count\": 1\n    },\n    {\n      \"shift_id\": \"2026_07_30_morning\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 5\n    },\n    {\n      \"shift_id\": \"2026_07_31_evening\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 2\n    },\n    {\n      \"shift_id\": \"2026_07_31_morning\",\n      \"state\": \"COMPLETED\",\n      \"outcome\": \"SUCCESS\",\n      \"job_count\": 2\n    }\n  ]\n}"
      }
    ],
    "structuredContent": {
      "found": true,
      "kit_id": "K001",
      "inventory": [
        {
          "kit_id": "K001",
          "color": "red",
          "size": "large",
          "quantity": 1
        },
        {
          "kit_id": "K001",
          "color": "red",
          "size": "small",
          "quantity": 1
        },
        {
          "kit_id": "K001",
          "color": "yellow",
          "size": "large",
          "quantity": 1
        },
        {
          "kit_id": "K001",
          "color": "yellow",
          "size": "small",
          "quantity": 1
        }
      ],
      "job_references": [
        {
          "shift_id": "2026_07_27_evening",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 4
        },
        {
          "shift_id": "2026_07_27_morning",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 5
        },
        {
          "shift_id": "2026_07_28_evening",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 2
        },
        {
          "shift_id": "2026_07_28_morning",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 3
        },
        {
          "shift_id": "2026_07_29_evening",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 3
        },
        {
          "shift_id": "2026_07_29_morning",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 3
        },
        {
          "shift_id": "2026_07_30_morning",
          "state": "COMPLETED",
          "outcome": "FAILURE",
          "job_count": 1
        },
        {
          "shift_id": "2026_07_30_morning",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 5
        },
        {
          "shift_id": "2026_07_31_evening",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 2
        },
        {
          "shift_id": "2026_07_31_morning",
          "state": "COMPLETED",
          "outcome": "SUCCESS",
          "job_count": 2
        }
      ]
    },
    "isError": false,
    "resultType": "complete"
  },
  "shift_comparison_result": {
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "northgate-moroop",
        "version": ""
      }
    },
    "content": [
      {
        "type": "text",
        "text": "{\n  \"shifts\": [\n    {\n      \"found\": true,\n      \"shift_id\": \"2026_07_27_evening\",\n      \"record_counts\": {\n        \"jobs\": 154,\n        \"operations\": 535,\n        \"dispatch_events\": 2145,\n        \"robot_state_cleaned\": 15038\n      },\n      \"job_outcomes\": [\n        {\n          \"value\": \"SUCCESS\",\n          \"count\": 153\n        },\n        {\n          \"value\": \"FAILURE\",\n          \"count\": 1\n        }\n      ],\n      \"job_states\": [\n        {\n          \"value\": \"COMPLETED\",\n          \"count\": 154\n        }\n      ],\n      \"operation_outcomes\": [\n        {\n          \"value\": \"SUCCESS\",\n          \"count\": 534\n        },\n        {\n          \"value\": \"FAILURE\",\n          \"count\": 1\n        }\n      ],\n      \"operation_states\": [\n        {\n          \"value\": \"COMPLETED\",\n          \"count\": 535\n        }\n      ],\n      \"dispatch_event_types\": [\n        {\n          \"value\": \"operation_start_requested\",\n          \"count\": 537\n        },\n        {\n          \"value\": \"operation_added\",\n          \"count\": 535\n        },\n        {\n          \"value\": \"operation_started\",\n          \"count\": 535\n        },\n        {\n          \"value\": \"operation_completed\",\n          \"count\": 534\n        },\n        {\n          \"value\": \"operation_start_denied\",\n          \"count\": 2\n        },\n        {\n          \"value\": \"operation_dispatcher_resumed\",\n          \"count\": 1\n        },\n        {\n          \"value\": \"operation_failed\",\n          \"count\": 1\n        }\n      ],\n      \"robot_states\": [\n        {\n          \"value\": \"Navigating\",\n          \"count\": 13353\n        },\n        {\n          \"value\": \"Idle\",\n          \"count\": 1685\n        }\n      ],\n      \"robot_stuck_reasons\": [\n        {\n          \"value\": \"None\",\n          \"count\": 15035\n        },\n        {\n          \"value\": \"ObstacleInTheWay\",\n          \"count\": 3\n        }\n      ],\n      \"telemetry_window_utc\": {\n        \"observed_start_utc\": \"2026-07-27T16:00:11.790000Z\",\n        \"observed_end_utc\": \"2026-07-28T00:02:30.450000Z\"\n      }\n    },\n    {\n      \"found\": true,\n      \"shift_id\": \"2026_07_27_morning\",\n      \"record_counts\": {\n        \"jobs\": 154,\n        \"operations\": 536,\n        \"dispatch_events\": 2149,\n        \"robot_state_cleaned\": 15194\n      },\n      \"job_outcomes\": [\n        {\n          \"value\": \"SUCCESS\",\n          \"count\": 154\n        }\n      ],\n      \"job_states\": [\n        {\n          \"value\": \"COMPLETED\",\n          \"count\": 154\n        }\n      ],\n      \"operation_outcomes\": [\n        {\n          \"value\": \"SUCCESS\",\n          \"count\": 536\n        }\n      ],\n      \"operation_states\": [\n        {\n          \"value\": \"COMPLETED\",\n          \"count\": 536\n        }\n      ],\n      \"dispatch_event_types\": [\n        {\n          \"value\": \"operation_start_requested\",\n          \"count\": 538\n        },\n        {\n          \"value\": \"operation_added\",\n          \"count\": 536\n        },\n        {\n          \"value\": \"operation_completed\",\n          \"count\": 536\n        },\n        {\n          \"value\": \"operation_started\",\n          \"count\": 536\n        },\n        {\n          \"value\": \"operation_start_denied\",\n          \"count\": 2\n        },\n        {\n          \"value\": \"operation_dispatcher_resumed\",\n          \"count\": 1\n        }\n      ],\n      \"robot_states\": [\n        {\n          \"value\": \"Navigating\",\n          \"count\": 13451\n        },\n        {\n          \"value\": \"Idle\",\n          \"count\": 1743\n        }\n      ],\n      \"robot_stuck_reasons\": [\n        {\n          \"value\": \"None\",\n          \"count\": 15157\n        },\n        {\n          \"value\": \"ObstacleInTheWay\",\n          \"count\": 33\n        },\n        {\n          \"value\": \"GoalObstructed\",\n          \"count\": 4\n        }\n      ],\n      \"telemetry_window_utc\": {\n        \"observed_start_utc\": \"2026-07-27T06:00:09.780000Z\",\n        \"observed_end_utc\": \"2026-07-27T14:07:32.240000Z\"\n      }\n    }\n  ]\n}"
      }
    ],
    "structuredContent": {
      "shifts": [
        {
          "found": true,
          "shift_id": "2026_07_27_evening",
          "record_counts": {
            "jobs": 154,
            "operations": 535,
            "dispatch_events": 2145,
            "robot_state_cleaned": 15038
          },
          "job_outcomes": [
            {
              "value": "SUCCESS",
              "count": 153
            },
            {
              "value": "FAILURE",
              "count": 1
            }
          ],
          "job_states": [
            {
              "value": "COMPLETED",
              "count": 154
            }
          ],
          "operation_outcomes": [
            {
              "value": "SUCCESS",
              "count": 534
            },
            {
              "value": "FAILURE",
              "count": 1
            }
          ],
          "operation_states": [
            {
              "value": "COMPLETED",
              "count": 535
            }
          ],
          "dispatch_event_types": [
            {
              "value": "operation_start_requested",
              "count": 537
            },
            {
              "value": "operation_added",
              "count": 535
            },
            {
              "value": "operation_started",
              "count": 535
            },
            {
              "value": "operation_completed",
              "count": 534
            },
            {
              "value": "operation_start_denied",
              "count": 2
            },
            {
              "value": "operation_dispatcher_resumed",
              "count": 1
            },
            {
              "value": "operation_failed",
              "count": 1
            }
          ],
          "robot_states": [
            {
              "value": "Navigating",
              "count": 13353
            },
            {
              "value": "Idle",
              "count": 1685
            }
          ],
          "robot_stuck_reasons": [
            {
              "value": "None",
              "count": 15035
            },
            {
              "value": "ObstacleInTheWay",
              "count": 3
            }
          ],
          "telemetry_window_utc": {
            "observed_start_utc": "2026-07-27T16:00:11.790000Z",
            "observed_end_utc": "2026-07-28T00:02:30.450000Z"
          }
        },
        {
          "found": true,
          "shift_id": "2026_07_27_morning",
          "record_counts": {
            "jobs": 154,
            "operations": 536,
            "dispatch_events": 2149,
            "robot_state_cleaned": 15194
          },
          "job_outcomes": [
            {
              "value": "SUCCESS",
              "count": 154
            }
          ],
          "job_states": [
            {
              "value": "COMPLETED",
              "count": 154
            }
          ],
          "operation_outcomes": [
            {
              "value": "SUCCESS",
              "count": 536
            }
          ],
          "operation_states": [
            {
              "value": "COMPLETED",
              "count": 536
            }
          ],
          "dispatch_event_types": [
            {
              "value": "operation_start_requested",
              "count": 538
            },
            {
              "value": "operation_added",
              "count": 536
            },
            {
              "value": "operation_completed",
              "count": 536
            },
            {
              "value": "operation_started",
              "count": 536
            },
            {
              "value": "operation_start_denied",
              "count": 2
            },
            {
              "value": "operation_dispatcher_resumed",
              "count": 1
            }
          ],
          "robot_states": [
            {
              "value": "Navigating",
              "count": 13451
            },
            {
              "value": "Idle",
              "count": 1743
            }
          ],
          "robot_stuck_reasons": [
            {
              "value": "None",
              "count": 15157
            },
            {
              "value": "ObstacleInTheWay",
              "count": 33
            },
            {
              "value": "GoalObstructed",
              "count": 4
            }
          ],
          "telemetry_window_utc": {
            "observed_start_utc": "2026-07-27T06:00:09.780000Z",
            "observed_end_utc": "2026-07-27T14:07:32.240000Z"
          }
        }
      ]
    },
    "isError": false,
    "resultType": "complete"
  },
  "investigation_search_result": {
    "_meta": {
      "io.modelcontextprotocol/serverInfo": {
        "name": "northgate-moroop",
        "version": ""
      }
    },
    "content": [
      {
        "type": "text",
        "text": "{\n  \"items\": [],\n  \"page\": {\n    \"limit\": 1,\n    \"offset\": 0,\n    \"total\": 0,\n    \"has_more\": false\n  }\n}"
      }
    ],
    "structuredContent": {
      "items": [],
      "page": {
        "limit": 1,
        "offset": 0,
        "total": 0,
        "has_more": false
      }
    },
    "isError": false,
    "resultType": "complete"
  },
  "invalid_filter_was_refused": true,
  "write_without_client_approval_was_refused": true,
  "refused_write_left_investigation_count_unchanged": true
}
```
