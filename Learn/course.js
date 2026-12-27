// The course as data. Everything after the assignment below is plain JSON,
// so Learn/tests/test_links.py can json.loads it and pin every link, cite and
// quoted number against the code. Edit it by hand; keep it valid JSON.
window.COURSE = {
 "version": 1,
 "title": "Learn the twins",
 "modules": [
  {
   "id": "M1",
   "title": "The roofline",
   "core": true,
   "idea": {
    "standard": "Whether a kernel — one program run on the GPU, this matmul — is limited by compute or by memory is a comparison: the kernel's multiply-adds per byte against one number of the chip, its ridge point. It is not a property of either alone.",
    "novice": "A chip can be held up by waiting for data (memory-bound) or by doing arithmetic (compute-bound). Which one wins depends on how much arithmetic the job gets for each byte fetched, measured against a break-even number that belongs to the chip."
   },
   "prereqs": [],
   "background": {
    "standard": "A matrix multiply is N³ multiply-adds, and data has to be loaded before anything can use it. Kernel above means a program run on the GPU, not an operating-system kernel. The simulator writes each multiply-add as a MAC (multiply-accumulate), so intensity appears on screen as MAC/byte.",
    "novice": "Multiplying two grids of numbers (matrices) is a lot of small multiply-then-add sums: for N-by-N grids, N × N × N of them. The numbers must be fetched from memory before the chip can use them. The screen shortens multiply-add to MAC (multiply-accumulate), so a line reading MAC/byte is sums per byte."
   },
   "objectives": [
    {
     "standard": "Define arithmetic intensity (multiply-adds per byte moved) and the ridge point (the die's multiply-adds per cycle divided by the bytes it can load per cycle).",
     "novice": "Say what arithmetic intensity is (how many multiply-add sums the job does for each byte it fetches) and what the ridge point is (the chip's break-even value of that number)."
    },
    {
     "standard": "Predict the memory-bound or compute-bound regime from those two numbers.",
     "novice": "Tell from those two numbers whether the chip is waiting for data (memory-bound) or busy with arithmetic (compute-bound)."
    },
    {
     "standard": "Explain why changing the playback speed never changes a number on the screen.",
     "novice": "Explain why making the animation faster or slower never changes any number on the screen."
    }
   ],
   "entries": [
    {
     "twin": "GPU",
     "port": 5173,
     "pageTitle": "GPU Matmul Visualizer",
     "name": "GPU die simulator",
     "links": [
      {
       "kind": "root",
       "label": "Open the simulator",
       "how": {
        "standard": "Leave everything as it opens: Generic-128, Matrix multiply, N 4, tile size 2, fp32. In the Roofline box read regime, intensity, ridge point and bytes moved. Change Precision (dtype) from fp32 to int8 and read them again. Put it back to fp32, drag the tile size to 1 and read intensity and bytes moved. Then switch the die profile to RTX-4060-Laptop and repeat the int8 change. Back on Generic-128 at fp32, read the load cycles and compute cycles lines in the same box, and watch them as you set Precision to fp16. The info dot beside the Run controls says what the Speed slider does.",
        "novice": "Leave everything as it opens (Generic-128, Matrix multiply, N 4, tile size 2, fp32). Find the box called Roofline and read four lines: regime, intensity, ridge point and bytes moved. The ridge point is the chip's break-even: when intensity is below it the chip waits on memory, and when intensity reaches it the chip is busy with arithmetic. Now change Precision (dtype) from fp32 to int8 and read the four lines again. Put it back to fp32, drag the tile size to 1 (a tile is the small block of the grid loaded at a time) and watch intensity and bytes moved. The box holds more lines than those four; two of them are load cycles and compute cycles, the turns the chip spends fetching and the turns it spends adding. Read that pair at fp32, then set Precision to fp16 and read it again. Ignore the rest for now — each line has its own small i if you want it. Last, open the small i beside the Run controls and read what Speed does."
       }
      },
      {
       "kind": "lesson",
       "hash": "#live/tour",
       "lesson": "the-roof",
       "label": "The CUDA lesson tour",
       "how": {
        "standard": "Press Next until the lesson called Find the roof (a recording, replayed). Its caption divides the copy's footprint — 0.537 GB, fixed by the lesson's source code, not a read-out — by the one figure the counters do show, Kernel time 2.20 ms, and gets about 244 GB/s against the laptop GPU's rated 256 GB/s. A separate line in the simulator's Roofline box, last bandwidth measurement, carries whatever a live run last posted to this backend, so it need not match the recording. The lessons before it are about thread blocks and placement; this module does not need them.",
        "novice": "Press Next until the lesson called Find the roof, and read its caption (it is a recording, played back). A program that only copies data measures how fast the memory can go: the caption divides the amount copied, 0.537 gigabytes, by the time on screen, 2.20 milliseconds, and gets about 244 gigabytes a second. The amount copied is not on the screen — it is set by the program's own code, and the caption tells you so. The laptop GPU's memory is rated 256 gigabytes a second, so the copy came close to the limit. That limit is the memory half of the ridge point. You can skip the lessons before it; they are about a different topic."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "On the Generic-128 die with N 4, tile size 2 and fp32, the simulator reads intensity 0.25 against a ridge point of 0.50, so the kernel is memory-bound. Keep the matmul and the tile size the same and change only the data type, from fp32 to int8. Does the kernel stay memory-bound?",
     "novice": "The simulator opens on a job where the chip gets 0.25 sums for each byte it fetches. This chip's break-even (its ridge point) is 0.50, so it is waiting on memory (memory-bound). Same job, same settings. You only shrink each number from 4 bytes to 1 byte. Is the chip still waiting on memory?"
    },
    "options": [
     "Yes, it stays memory-bound",
     "No, it becomes compute-bound",
     "It becomes compute-bound only if N also grows"
    ],
    "answer": 1,
    "reveal": {
     "standard": "No. A quarter of the bytes carry the same multiply-adds, so intensity goes from 0.25 to 1.00 and clears the ridge at 0.50. The answer belongs to the pair, not to the kernel: on the RTX-4060-Laptop profile the ridge point is 2.00, the same change again reaches 1.00, and the kernel stays memory-bound. One caution before you carry this to real silicon: here the ridge is held still while intensity moves, because the die's multiply-adds per cycle do not depend on the data type. On a part with tensor cores they do. Set Execution to tensor on RTX-4060-Laptop and the ridge moves with the format: fp16 gives a ridge of 8.00 against intensity 0.50, and int8 a ridge of 16.00 against intensity 1.00 — each drop in precision leaves the kernel further below the ridge, not above it. (In tensor mode fp32 is greyed out; that die has no fp32 tensor path.) The twin's Execution and Precision info dots say why: low precision buys arithmetic throughput faster than it saves bytes, which usually makes a kernel more memory-bound, not less.",
     "novice": "No. Each number is a quarter of the size, so the same sums need a quarter of the bytes. Sums per byte go from 0.25 to 1.00, which is past this chip's break-even of 0.50, so the chip stops waiting on memory and is busy with arithmetic (compute-bound). On a chip with a higher break-even the same change would not be enough: the laptop GPU in the list has a ridge point of 2.00 and stays memory-bound. One caution: this works because the break-even stays put while sums per byte move. On real chips with special arithmetic units (tensor cores) the break-even moves too, and usually further. Switch Execution to tensor on the laptop GPU and watch the break-even climb as the numbers get smaller: 8.00 at fp16, 16.00 at int8, while sums per byte only reach 0.50 and 1.00. Smaller numbers bought more arithmetic than they saved fetching, so the chip waits on memory even harder."
    },
    "cite": [
     "GPU/backend/tests/test_bandwidth.py::test_regime_flips_with_dtype",
     "GPU/backend/tests/test_profiles.py::test_ridge_point_right_of_generic"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Shrinking the tile moves arithmetic intensity which way, and why?",
      "novice": "You dragged the tile size from 2 to 1. Which way did intensity go, and what happened to bytes moved?"
     },
     "a": {
      "standard": "Down: 0.25 at tile size 2, 0.13 at tile size 1, with bytes moved going from 256 to 512. A smaller tile reuses each loaded value fewer times, so more bytes move for the same multiply-adds. Each trip is lighter; there are more of them.",
      "novice": "Down, from 0.25 to 0.13, and bytes moved doubled from 256 to 512. With a smaller tile each fetched number is used fewer times before it is fetched again, so the same sums cost more fetching. Each trip to memory is lighter, but there are many more trips."
     },
     "cite": [
      "GPU/backend/tests/test_bandwidth.py::test_smaller_tiles_lower_intensity_toward_memory_bound"
     ]
    },
    {
     "q": {
      "standard": "In a memory-bound run, which total is larger: load cycles or compute cycles? What does the twin call a tie?",
      "novice": "When the chip is waiting on memory (memory-bound), which does it spend more turns on: loading data or computing? The screen calls those turns load cycles and compute cycles. What does the simulator say when the two are equal?"
     },
     "a": {
      "standard": "Load cycles. Intensity below the ridge point is the same statement as load cycles exceeding compute cycles. At the ridge they are equal (fp16 at tile size 2 gives 16 and 16, intensity 0.50), and the twin calls that compute-bound.",
      "novice": "Loading — load cycles 32 against compute cycles 16 as it opens. Being below the break-even and spending more turns loading than computing are the same fact said two ways. When the two lines are exactly equal (set Precision to fp16: 16 and 16, intensity 0.50) the simulator calls it compute-bound."
     },
     "cite": [
      "GPU/backend/tests/test_bandwidth.py::test_regime_consistent_with_cycle_totals"
     ]
    },
    {
     "q": {
      "standard": "Where does the timer that animates the die live, and why there?",
      "novice": "You change Speed and the animation runs faster. Which numbers on the screen change, and why?"
     },
     "a": {
      "standard": "In the browser, in GPU/frontend/src/App.tsx. The engine returns a finished list of states and holds no timers, so the same inputs always give the same trace: it can be replayed, stepped and tested, and speed is a viewing choice. The component suite enforces it by parsing the engine's imports; nothing but pure modules is allowed in.",
      "novice": "None of them. The simulator's back end works out every frame in advance and hands over the finished list; the web page just flips through it at the speed you chose. Because the list is worked out once, it can be replayed and checked, and Speed is only a choice about how you watch it."
     },
     "cite": [
      "GPU/backend/tests/test_power.py::test_engine_stays_pure_with_power"
     ]
    }
   ],
   "pins": [],
   "bridge": {
    "text": {
     "standard": "A GPU is a chip. Before it computes anything, the box around it has to power on, and in a server that box has its own small computer that never sleeps. The next module turns on an R760.",
     "novice": "A GPU is one chip inside a bigger machine. Next, watch that machine switch on, starting with the small helper computer that is awake even when the server looks off."
    },
    "next": "M2",
    "also": [
     {
      "module": "N1",
      "text": {
       "standard": "The chip in this module ships on a card, and the card has a power path of its own: the NVIDIA track starts there.",
       "novice": "This chip comes on a card you can hold, and the card has to be fed. A separate NVIDIA track starts with that."
      }
     }
    ]
   }
  },
  {
   "id": "M2",
   "title": "A server wakes up",
   "core": true,
   "idea": {
    "standard": "A plugged-in server is never really off, and one stage of switching it on dwarfs the rest.",
    "novice": "As soon as a server is plugged in, a small management computer inside it is already running. And when the server is switched on, one stage takes far longer than the others; it is not the one most people guess."
   },
   "prereqs": [],
   "background": {
    "standard": "A server has CPUs, memory modules (DIMMs), drives and fans.",
    "novice": "A server is a computer built for a rack. It has processors (CPUs), memory modules, drives and fans."
   },
   "objectives": [
    {
     "standard": "Put the power-on phases in the order the twin labels them, word for word: off — AC only, standby power, iDRAC booting, host power-on, POST, boot device, operating system.",
     "novice": "Put the stages in order, using the words on the model's own screen: off — AC only, standby power, iDRAC booting (the helper computer), host power-on (the main computer), start-up checks (POST), boot device, operating system."
    },
    {
     "standard": "Explain why the baseboard management controller (BMC; Dell's is called iDRAC) boots before the host, meaning the server's main processors and everything they run.",
     "novice": "Explain why the small helper computer starts before the main computer does. Its general name is a baseboard management controller, BMC for short; Dell's is called iDRAC."
    },
    {
     "standard": "Name the longest stage, say why it cannot be hardcoded, and say when it has to run again.",
     "novice": "Name the slowest stage, say why it cannot be worked out once at the factory, and say when it has to be done again."
    }
   ],
   "entries": [
    {
     "twin": "DellPowerEdgeR760",
     "port": 5174,
     "trace": "poweron",
     "name": "PowerEdge R760 power-on",
     "pageTitle": "PowerEdge R760 Inside",
     "links": [
      {
       "kind": "tour",
       "id": "memory-training",
       "label": "Guided tour, at DDR5 memory training",
       "lockedLabel": "Guided tour, at the long pause",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat if the chassis is new to you.",
        "novice": "New to this? The link opens the tour in the middle. Press Previous until the first beat and watch the tour through before you open the trace below."
       }
      },
      {
       "kind": "step",
       "value": 8,
       "expectPhase": "post",
       "label": "Power-on trace, paused on memory training",
       "lockedLabel": "Power-on trace, paused on the longest stage",
       "how": {
        "standard": "The link counts steps from zero, so it lands on what the twin's Telemetry panel calls step 9 / 15. The twin numbers steps from one, and so do the answers below.",
        "novice": "The model counts its steps from one, and the answers below use the numbers you see on its screen."
       }
      }
     ]
    },
    {
     "twin": "DellIDRAC",
     "port": 5177,
     "trace": "bringup",
     "name": "iDRAC9 bring-up",
     "pageTitle": "iDRAC9 Inside",
     "links": [
      {
       "kind": "tour",
       "id": "always-on",
       "label": "Guided tour, at the always-on beat"
      },
      {
       "kind": "step",
       "value": 8,
       "expectPhase": "services",
       "label": "Bring-up trace, paused on Lifecycle Controller init",
       "lockedLabel": "Bring-up trace, paused on its longest stage"
      }
     ],
     "note": {
      "standard": "The two twins were drawn separately and their illustrative numbers are not reconciled. Watts: the R760 reads 15 W on the step it labels standby power and 20 to 22 W across the two it labels iDRAC booting — whole-chassis figures, host off throughout — while the iDRAC trace reads 4 to 8 W for the management controller's own domain. Clocks: both start when AC is applied, and they still disagree. The R760 has iDRAC taking a hardware inventory at t+45 s, but they are not describing the same work — that inventory is the sideband walk over I2C and PMBus, while the iDRAC twin's t+55 s step is the Lifecycle Controller reconciling its stored repository against it. Nothing the R760 shows waits on that: its host power-on is at t+60 s, after both.",
      "novice": "This second model zooms in on the helper computer alone. The two models were built separately, so their numbers do not line up. Power: the first reads 15 watts on the step it calls standby power and 20 to 22 watts while the helper computer boots, and those are figures for the whole server; this one reads 4 to 8 watts for the helper computer by itself. Time: both clocks start when the cords go in, but the two models count different work, so do not try to match one step against the other. All of the figures are illustrative."
     }
    }
   ],
   "predict": {
    "q": {
     "standard": "Which stage of the R760 power-on takes longest: the iDRAC boot, DDR5 memory training, or the operating system load?",
     "novice": "Switching on a server has several stages. Which one takes the longest: the helper computer (iDRAC) starting, the memory (DDR5) learning its timing, or the operating system loading?"
    },
    "options": [
     {
      "standard": "The iDRAC boot",
      "novice": "The helper computer (iDRAC) starting"
     },
     {
      "standard": "DDR5 memory training",
      "novice": "The memory (DDR5) learning its timing, called memory training"
     },
     {
      "standard": "The operating system load",
      "novice": "The operating system loading"
     }
    ],
    "answer": 1,
    "reveal": {
     "standard": "DDR5 memory training, inside POST: step 9 of 15 on the twin's screen. Its text says it is the longest stage, the elapsed clock jumps from t+70 s to t+180 s across it, and Run dwells there. The dwell is the trace's cycle cost — a relative weight, not seconds: 6 here, the unique maximum. It is ranked to follow the printed durations rather than scaled to them, so the long stages hold the screen and the short ones flick past, but 110 s does not dwell thirteen times as long as 8 s. What training finds is the per-lane electrical set — signal timing and voltage on each wire — whose margins are specific to this board and these parts and too fine to hardcode. The results are cached, so later boots are much faster, and training runs in full again when the cache no longer applies, such as after a memory change.",
     "novice": "The memory learning its timing (step 9 of 15 on the model's screen). On each wire between the processor and every memory module, the signal timing and voltage have to be tuned for this particular board before the computer can trust what it reads, and that takes longer than anything else: the model's clock jumps from 70 seconds to 180 seconds on that one step, and Run lingers there. The results are saved, so later starts are much quicker."
    },
    "cite": [
     "DellPowerEdgeR760/backend/tests/test_engine.py::test_memory_training_is_the_longest_stage"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Does iDRAC come up before or after someone presses the power button?",
      "novice": "Does the helper computer (iDRAC) start before or after someone presses the power button?"
     },
     "a": {
      "standard": "Before. On the twin's screen the phase labelled iDRAC booting is steps 3 and 4 of 15, and host power-on begins at step 5. The second iDRAC step takes a hardware inventory while the host is still off.",
      "novice": "Before. On the model's screen, steps 3 and 4 of 15 are labelled iDRAC booting, and main power does not come on until step 5. In step 4 the helper computer is already listing the server's parts while the server itself is still off."
     },
     "cite": [
      "DellPowerEdgeR760/backend/tests/test_engine.py::test_trace_invariants"
     ]
    },
    {
     "q": {
      "standard": "In the iDRAC twin, what is the most the counter labelled BMC domain draw ever reads?",
      "novice": "In the iDRAC model, find the counter labelled BMC domain draw (BMC is the general name for a helper computer like iDRAC). What is the most it ever reads?"
     },
     "a": {
      "standard": "8 W. The host never powers on during iDRAC's own bring-up, so nothing larger ever draws; the twin's test would fail the trace above 20 W. This is the controller's own domain, not the 15 to 22 W the R760 twin shows for the whole chassis with its host off.",
      "novice": "8 watts, about a night-light. The big server is never switched on in this model, so nothing bigger ever draws power. The 15 to 22 watts you saw in the first model was for the whole server with its main power off, not the helper computer alone."
     },
     "cite": [
      "DellIDRAC/backend/tests/test_engine.py::test_host_never_powers_on"
     ]
    },
    {
     "q": {
      "standard": "Which iDRAC stage is the longest, and how can you tell from the screen?",
      "novice": "Which stage of the helper computer's start-up is the longest, and how can you tell from the screen?"
     },
     "a": {
      "standard": "Lifecycle Controller initialization, step 9 of 14 on screen. Run lingers on it and the elapsed clock jumps 25 s across it, from t+30 s to t+55 s, more than on any other step. In the trace that dwell is a cycle cost of 6, the unique maximum.",
      "novice": "Lifecycle Controller initialization, step 9 of 14 on the screen. Run lingers on it, and the clock jumps 25 seconds on that one step, from 30 to 55 seconds, more than on any other."
     },
     "cite": [
      "DellIDRAC/backend/tests/test_engine.py::test_lifecycle_controller_is_the_longest_stage"
     ]
    },
    {
     "q": {
      "standard": "Why can the R760's longest stage not be hardcoded, and why is a second boot faster?",
      "novice": "Why can the memory's timing not be set once at the factory, and why is the second start-up quicker?"
     },
     "a": {
      "standard": "The signal margins at DDR5 speeds are specific to this board and these parts, too fine to hardcode, so the processors have to find them by training. The results are cached, so later boots skip most of the work until the cache no longer applies.",
      "novice": "At these speeds the right timing depends on this exact board and these exact memory modules, so the server has to find it by trying. It saves what it learned, so the next start-up is much quicker."
     },
     "cite": [
      "DellPowerEdgeR760/backend/tests/test_engine.py::test_memory_training_is_the_longest_stage"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellPowerEdgeR760",
     "step": 8,
     "field": "cycle_cost",
     "value": 6
    },
    {
     "twin": "DellPowerEdgeR760",
     "step": 3,
     "field": "phase",
     "value": "bmc"
    },
    {
     "twin": "DellPowerEdgeR760",
     "step": 4,
     "field": "phase",
     "value": "poweron"
    },
    {
     "twin": "DellIDRAC",
     "agg": "max",
     "field": "power_watts",
     "value": 8
    },
    {
     "twin": "DellIDRAC",
     "step": 8,
     "field": "cycle_cost",
     "value": 6
    }
   ],
   "bridge": {
    "text": {
     "standard": "The R760 reached its operating system idling with the fans at a quarter speed. Now leave it running and warm the room. The next module is the same machine in the physics simulator.",
     "novice": "The server is on and quiet. Next, keep it running and make the room hotter, and watch what the fans do about it."
    },
    "next": "M3"
   },
   "failures": [
    {
     "twin": "DellIDRAC",
     "port": 5177,
     "trace": "bringup",
     "name": "iDRAC9: a firmware update that rolls back",
     "scenario": "firmware-update-rollback",
     "at": {
      "kind": "step",
      "value": 7,
      "expectPhase": "bootcheck"
     },
     "label": "Firmware rollback trace, paused where the new image fails its boot check",
     "lockedLabel": "Firmware rollback trace, paused part-way through the update",
     "how": {
      "standard": "It opens on step 8 of 12, the boot check. Keep stepping: the message identifiers quoted below are on step 11, iDRAC returns on the old version, and step 12 is what the administrator is left with. Watch the bootable-images counter on the way — it reads 2 again on step 5, and that step's own text says why that count is wrong.",
      "novice": "It opens part-way through, on screen 8 of 12. Press Step to carry on to the end: screen 11 is the management computer coming back, and screen 12 is what is left for whoever has to fix it. Watch the count of good copies as you go — screen 5 explains why the count there cannot be trusted."
     },
     "q": {
      "standard": "An administrator pushes an iDRAC firmware update to a server running production workloads. iDRAC restarts to take it, and the new image fails its boot check. What happens to the workload on the host, and how many bootable iDRAC images are left at the end?",
      "novice": "Someone updates the small management computer inside a busy server. The update turns out to be bad and the management computer has to restart. Does the work the server is doing stop? And how many good copies of the management software are left afterwards?"
     },
     "options": [
      {
       "standard": "The host reboots with iDRAC; two images remain",
       "novice": "The server restarts along with the management computer; two good copies remain"
      },
      {
       "standard": "The host keeps running; one bootable image remains",
       "novice": "The server keeps working; one good copy remains"
      },
      {
       "standard": "The host keeps running; two images remain, as before",
       "novice": "The server keeps working; two good copies remain, as before"
      }
     ],
     "answer": 1,
     "a": {
      "standard": "The host stays powered on every step. Dell's guidance is that only the iDRAC reboots and the running operating system is not affected; people in the room may notice the fans ramp while it is away. What is lost is the management plane, for a bounded time: 120 s in the trace (illustrative); the twin's own test fails the trace if it exceeds 300 s. The update was signature-verified and written only to the inactive partition, so iDRAC comes back on partition A and version 7.10.30.00, and the Lifecycle log line on step 11 carries SUP0516, RAC0182, then SUP0520. Only 1 of 2 images is bootable until a good image is flashed again. Three things here are weaker than the rest: Dell documents the two images but the automatic switch between them is inferred; that message sequence is published for an iDRAC10 case on 17G servers, and is carried here because the identifiers are Dell's common ones, not because it was observed on an iDRAC9; and real failures do not always end this cleanly. The twin's own step text says the same.",
      "novice": "The server's work carries on the whole time. Only the management computer restarts, and for about two minutes in this model (an illustrative figure) nobody can reach it remotely. The fans may get loud while it is away. The bad update was only ever written to the spare copy, so the management computer starts again from the old, untouched copy and reports the old version. The cost is that it now has one good copy instead of two, until someone installs a good update. Two honesty notes: the exact log messages the model shows come from Dell's write-up of a newer model, and real failures are sometimes messier than this."
     },
     "cite": [
      "DellIDRAC/backend/tests/test_firmware_rollback.py::test_the_host_power_state_never_changes",
      "DellIDRAC/backend/tests/test_firmware_rollback.py::test_there_is_always_one_bootable_image",
      "DellIDRAC/backend/tests/test_firmware_rollback.py::test_management_outage_is_real_and_bounded"
     ],
     "pins": [
      {
       "step": 10,
       "field": "managementOutageSeconds",
       "value": 120
      },
      {
       "step": 11,
       "field": "bootableImages",
       "value": 1
      },
      {
       "step": 11,
       "field": "runningVersion",
       "value": "7.10.30.00"
      },
      {
       "step": 7,
       "field": "hostPowered",
       "value": true
      }
     ]
    }
   ]
  },
  {
   "id": "M3",
   "title": "Heat in one box",
   "core": true,
   "idea": {
    "standard": "Fans are part of the load they cool, and fan power goes as the cube of fan speed.",
    "novice": "Fans use electricity too, so cooling a server makes it draw more power. Spinning a fan a little faster costs a lot more energy."
   },
   "prereqs": [
    "M2"
   ],
   "background": {
    "standard": "Power drawn by a server ends up as heat in the room.",
    "novice": "All the electricity a server uses ends up as heat in the room."
   },
   "objectives": [
    {
     "standard": "State the power balance the simulator holds at every one-second step: the component watts sum to the DC total, and wall (AC) power is DC divided by the power supplies' efficiency.",
     "novice": "Add up what every part of the server uses, and say how that total compares with what the meter at the wall reads."
    },
    {
     "standard": "Explain the fan-power feedback loop.",
     "novice": "Explain why hotter air makes the server use more electricity even though its work has not changed."
    },
    {
     "standard": "Predict what losing a fan costs.",
     "novice": "Say what it costs when one fan breaks."
    }
   ],
   "entries": [
    {
     "twin": "DellPowerEdgeR760Thermal",
     "port": 5203,
     "pageTitle": "R760 Power &amp; Thermal Simulator",
     "name": "R760 power and thermal simulator",
     "links": [
      {
       "kind": "scenario",
       "id": "fan-feedback",
       "title": "The fan-power feedback loop",
       "label": "The fan-power feedback loop",
       "how": {
        "standard": "The run starts at ×1; pick a faster speed. The inlet steps from 22 to 40 °C at t+180 s. Watch the fan power (overhead) row and the CPU power row, not only the wall total, and let the run reach its end: the before-and-after table keeps the t+179 s baseline, including total DC power, and its change column is the settled answer. Then turn on Explain mode and read the notes under wall power and under ΔT front→back; two of the checks below are answered there.",
        "novice": "The run starts slowly; pick a faster speed. Three minutes in, the room goes from 22 to 40 degrees. Watch the row called fan power (overhead) and the row called CPU power, not only the big wall-power number, and let the run reach the end. The table under the text remembers what every reading was just before the room heated up, so you can compare. Then switch on Explain mode and read the notes under wall power and under ΔT front→back (how much hotter the air is at the back than at the front)."
       }
      },
      {
       "kind": "scenario",
       "id": "kill-a-fan",
       "title": "Kill a fan",
       "label": "Kill a fan",
       "how": {
        "standard": "One fan of six fails at t+180 s under HPC load. Read fan power (overhead) in the before-and-after table, and airflow in the instruments. Then run the two-fan case yourself: pick the Balanced build and the HPC workload at the default 22 °C inlet, run to about t+240 s so the boost is over and the fans have stopped hunting, take your baseline there, and click two fans in the chassis drawing to fail them. Reading before t+240 s mixes the end of the boost into the comparison. The twin also grades this one: open Labs in the header and pick \"Lose a fan, keep the clocks\".",
        "novice": "One of the six fans breaks three minutes in. Read the fan power row in the table, and the airflow reading in the instruments. Then try two broken fans yourself: choose the Balanced build and the HPC workload (a heavy computing job) with the room at 22 degrees, let the run reach about four minutes so the first-minute sprint is over and the fans have stopped hunting, write down the readings there, and then click two fans in the drawing to break them. Reading earlier than that mixes the end of the sprint into your comparison. The simulator can also mark this exercise for you: open Labs at the top of the page and pick \"Lose a fan, keep the clocks\"."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "The workload never changes and the processors' own power does not move. Three minutes in, the inlet air rises from 22 to 40 °C. The wall meter reads about 715 W before the step. What does it read after?",
     "novice": "The server keeps doing exactly the same work, and the processors keep using the same electricity. Then the room goes from 22 to 40 degrees. The meter at the wall reads about 715 watts before that. What does it read after?"
    },
    "options": [
     "About 715 watts — the work has not changed",
     "About 765 watts",
     "About 915 watts"
    ],
    "answer": 1,
    "reveal": {
     "standard": "About 765 W — 767 W in this run, up roughly 50 W at constant work. The fans ramp from just over half speed to about 90% to hold the silicon at temperature, and fan watts are part of the DC sum at every one-second step, so fan power goes from about 16 W to about 65 W while CPU power does not move (illustrative). The cube law sets the size of the bill: near the top of the fan curve it costs this much, near the bottom almost nothing. Read the CPU row as the model's choice, not the hall's: here CPU power is a function of utilisation alone, while real silicon leaks more when it is hot, so a real box would rise a little more than the fan term alone.",
     "novice": "About 765 watts — 767 in this run, roughly 50 watts more for exactly the same work. The fans have to spin faster to keep the chips cool, and the fans' own electricity is part of the bill: they go from about 16 watts to about 65 watts while the processors stay where they were. Spinning a fan a little faster costs a lot more, which is why the extra 50 watts is nearly all fans. One thing to know: in this model the processors use the same watts hot as cold. Real chips leak a little more when hot, so a real server would rise slightly more than this one."
    },
    "cite": [
     "DellPowerEdgeR760Thermal/backend/tests/test_engine.py::test_guided_fan_feedback_raises_wall_power_at_constant_work",
     "DellPowerEdgeR760Thermal/backend/tests/test_engine.py::test_power_balance_every_tick"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "On the Balanced build under HPC load at 22 °C inlet, fail two of the six fans. Do the CPUs throttle?",
      "novice": "In the simulator pick the Balanced build and the HPC workload, then click two fans to break them. Do the processors have to slow down to stay cool?"
     },
     "a": {
      "standard": "No. The four survivors ramp from about 56% to about 84% and hold the CPUs at 85 °C at full clocks; fan power more than doubles, from about 16 W to about 35 W (both readings settled, so take the baseline after about t+240 s and the new figure a minute or two after the failure). The margin is the inlet: at 35 °C the four survivors pin at 100% and the CPUs run about 5 °C hotter, still under the 98 °C throttle line (illustrative).",
      "novice": "No. The four remaining fans spin faster (about 84% instead of 56%) and the processors carry on at full speed. The price is fan power, which more than doubles. In a hotter room the four fans would run flat out and the processors would get warmer."
     },
     "cite": [
      "DellPowerEdgeR760Thermal/backend/tests/test_engine.py::test_fan_failure_survivors_ramp"
     ]
    },
    {
     "q": {
      "standard": "Why do five fans at a higher speed use more power than six at a lower speed?",
      "novice": "Why do five fans working harder use more electricity than six fans taking it easy?"
     },
     "a": {
      "standard": "The heat load fixes the airflow the box needs, and airflow goes linearly with speed, so five fans must each run at 6/5 of the old speed. Fan power goes with the cube of speed: 5 × (6/5)³ is 8.64 against 6, or 1.44 times. The kill-a-fan run shows it: fan power (overhead) goes from about 16 W to about 23 W while airflow stays at about 71 CFM. The 1.44 is this model's arithmetic, not a machine's: it adds the survivors' airflow linearly, with no system curve and no leak back through the stopped rotor, so real N+1 cover costs more than this (the twin's footnote says so).",
      "novice": "Doubling a fan's speed moves twice the air but costs eight times the electricity. The server still needs the same amount of air, so five fans each have to spin faster than six did, and that extra speed is expensive. In the run, fan power goes from about 16 to about 23 watts while the airflow stays the same. Be careful carrying that size of cost to real hardware: this model simply adds up the air the running fans move, so the survivors make up the loss exactly, and a real machine recovers less."
     },
     "cite": [
      "DellPowerEdgeR760Thermal/backend/tests/test_engine.py::test_guided_kill_a_fan_costs_fan_watts"
     ]
    },
    {
     "q": {
      "standard": "Once temperatures have settled, what sets the air's temperature rise through the box? Explain mode shows it under ΔT front→back.",
      "novice": "Once temperatures stop changing, what decides how much hotter the air is at the back than at the front?"
     },
     "a": {
      "standard": "ΔT = DC / (ṁ·cp): the heat, which is the DC power, divided by the mass flow of air times air's heat capacity. More watts or less air means a larger rise.",
      "novice": "How much heat the server makes, and how much air the fans push through. More heat or less air means hotter air out the back."
     },
     "cite": [
      "DellPowerEdgeR760Thermal/backend/tests/test_engine.py::test_heat_balance_at_steady_state"
     ]
    },
    {
     "q": {
      "standard": "Before the inlet step in the fan-feedback run, the wall reads about 715 W and DC about 674 W. What is the supply efficiency, and where do the other watts go?",
      "novice": "Before the room heats up, the wall power reads about 715 watts but the parts inside add up to about 674 watts. Where does the difference go?"
     },
     "a": {
      "standard": "About 94%: 674 ÷ 715. The remaining 41 W or so is lost in the power supplies as heat. Explain mode gives the rule as P_wall = P_dc / η, with η read off the supplies' load curve.",
      "novice": "Into the power supplies themselves. They turn wall electricity into the kind the parts use and waste about 6% doing it, around 41 watts here, which also becomes heat."
     },
     "cite": [
      "DellPowerEdgeR760Thermal/backend/tests/test_engine.py::test_wall_power_is_dc_over_efficiency"
     ]
    }
   ],
   "pins": [],
   "lab": {
    "twin": "DellPowerEdgeR760Thermal",
    "port": 5203,
    "id": "psu-sweet-spot",
    "title": "Find the PSU sweet spot",
    "difficulty": 1,
    "label": "Open the lab: Find the PSU sweet spot",
    "goal": {
     "standard": "Size the R760's power supplies to the load the build actually carries: keep the redundant pair, keep real work coming out, and push the mean supply efficiency up. The module's feedback loop is the trap — the fans are load too, so a hotter build moves the efficiency point you were aiming at.",
     "novice": "Pick power supplies that match what this server really draws. Keep two of them, so one can fail and the server stays up, and keep the server doing real work. Then waste as little electricity in the supplies as you can. The catch is the one from this module: the fans are part of the load, so cooling the machine changes the number you are trying to improve."
    },
    "lever": {
     "standard": "The lever is the gap between the supplies' rating and the peak the build reaches, read against the efficiency curve in Explain mode.",
     "novice": "The thing to change is how big the supplies are compared with the most the server ever draws. Explain mode shows the curve you are sitting on."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "DellPowerEdgeR760Thermal/backend/tests/test_labs.py::test_lab_invariants",
     "DellPowerEdgeR760Thermal/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "One R760 moves its heat with air. An eight-GPU server draws around 11 kW in the next module's twin (illustrative), and at that density air starts to run out. The next module scales the box up.",
     "novice": "One ordinary server can be cooled with fans. Servers packed with GPUs make far more heat. Next, see what changes when a box holds eight GPUs, then a whole rack holds seventy-two."
    },
    "next": "M4"
   },
   "scenarioPins": [
    {
     "twin": "DellPowerEdgeR760Thermal",
     "scenario": "fan-feedback",
     "step": 179,
     "field": "acPowerW",
     "value": 715
    },
    {
     "twin": "DellPowerEdgeR760Thermal",
     "scenario": "fan-feedback",
     "step": 179,
     "field": "dcPowerW",
     "value": 674
    },
    {
     "twin": "DellPowerEdgeR760Thermal",
     "scenario": "fan-feedback",
     "step": 179,
     "field": "fanPowerW",
     "value": 16
    },
    {
     "twin": "DellPowerEdgeR760Thermal",
     "scenario": "fan-feedback",
     "step": -1,
     "field": "fanPowerW",
     "value": 65
    },
    {
     "twin": "DellPowerEdgeR760Thermal",
     "scenario": "fan-feedback",
     "step": -1,
     "field": "acPowerW",
     "value": 767
    },
    {
     "twin": "DellPowerEdgeR760Thermal",
     "scenario": "kill-a-fan",
     "step": -1,
     "field": "fanPowerW",
     "value": 23
    },
    {
     "twin": "DellPowerEdgeR760Thermal",
     "scenario": "kill-a-fan",
     "step": -1,
     "field": "airflowCfm",
     "value": 71
    }
   ]
  },
  {
   "id": "M4",
   "title": "Eight GPUs, then seventy-two",
   "core": true,
   "idea": {
    "standard": "How many GPUs can address each other's memory over NVLink, and where that group's wall sits, is the design decision.",
    "novice": "Fast links between GPUs can make many of them act as one big GPU. How big that group can get, one box or one whole rack, shapes everything else."
   },
   "prereqs": [
    "M2",
    "M3"
   ],
   "background": {
    "standard": "A server boots its host first, and fans are part of the load. NVLink is NVIDIA's GPU-to-GPU link, NVSwitch is the switch chip for it, and a domain is the set of GPUs that can read and write each other's memory over it.",
    "novice": "A server starts its ordinary computer first, and its fans are part of what it has to power. NVIDIA calls its fast GPU-to-GPU link NVLink, and calls a group of GPUs joined by it a domain."
   },
   "objectives": [
    {
     "standard": "Say how the NVLink domain comes into being, and what decides its size.",
     "novice": "Say how the group of joined GPUs (the NVLink domain) comes into being."
    },
    {
     "standard": "Locate the domain wall: the chassis for the XE9680, the rack for the XE9712.",
     "novice": "Say where the group ends: the metal box for the XE9680, the whole rack for the XE9712."
    },
    {
     "standard": "Explain why the rack proves its coolant flow before it powers any silicon, and compare what air and liquid cooling cost.",
     "novice": "Explain why the rack starts its cooling liquid before its chips, and compare what fans and pumps cost in electricity."
    }
   ],
   "entries": [
    {
     "twin": "DellPowerEdgeXE9680",
     "port": 5201,
     "trace": "poweron",
     "pageTitle": "PowerEdge XE9680 Inside",
     "name": "PowerEdge XE9680 (eight GPUs)",
     "links": [
      {
       "kind": "tour",
       "id": "domain-stops-at-eight",
       "label": "Guided tour, where the domain stops at eight",
       "lockedLabel": "Guided tour, at the domain",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "fuse",
       "label": "Power-on trace, at the fuse",
       "how": {
        "standard": "The link counts steps from zero; the twin's Telemetry panel counts from one, and so do the answers below.",
        "novice": "The model counts its steps from one, and the answers below use the numbers on its screen."
       },
       "lockedLabel": "Power-on trace, at the domain"
      },
      {
       "kind": "phase",
       "value": "fabric",
       "label": {
        "standard": "Power-on trace, as the NICs join",
        "novice": "Power-on trace, as the network cards join"
       }
      }
     ]
    },
    {
     "twin": "DellPowerEdgeXE9712",
     "port": 5181,
     "trace": "poweron",
     "pageTitle": "PowerEdge XE9712 Inside",
     "name": {
      "standard": "PowerEdge XE9712 (GB200 NVL72 rack)",
      "novice": "PowerEdge XE9712 (a whole rack of 72 GPUs)"
     },
     "note": {
      "standard": "The same question one size up. The XE9680 ends its domain at the sheet metal; this twin moves the wall out to the rack, so the fuse joins 72 GPUs instead of 8 — and the cooling has to change with it, which is the second thing to watch here.",
      "novice": "The same question, one size bigger. In the box above, the group of joined GPUs stops at the edge of the metal case. Here the whole rack is the machine, so the group is 72 — and the cooling has to change to match, which is the other thing to watch."
     },
     "links": [
      {
       "kind": "tour",
       "id": "atomic-fuse",
       "label": "Guided tour, at the atomic fuse",
       "lockedLabel": "Guided tour, at the domain",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "tour",
       "id": "liquid-before-silicon",
       "label": "Guided tour, at liquid before silicon"
      },
      {
       "kind": "phase",
       "value": "fused",
       "label": "Power-on trace, at the fuse",
       "lockedLabel": "Power-on trace, at the domain"
      }
     ]
    },
    {
     "twin": "PhysicsCompute",
     "port": 5205,
     "pageTitle": "AI Compute &middot; Power &amp; Thermal Simulator",
     "name": "AI compute physics",
     "links": [
      {
       "kind": "scenario",
       "id": "air-vs-liquid",
       "title": "Air vs liquid",
       "label": "Air vs liquid",
       "how": {
        "standard": "Pick a faster speed and let both runs settle. Read the cooling overhead row in the A/B panel above the instruments: the share of electricity spent on fans and pumps rather than on computing, for the rack and for one XE9680 with 1,000 W GPUs.",
        "novice": "Pick a faster speed and wait for the numbers to settle. Find the row called cooling overhead in the A/B panel: it is the share of the electricity that goes on fans and pumps instead of computing. Compare the rack with the single box beside it."
       }
      }
     ],
     "note": {
      "standard": "The same two machines, running instead of booting. Moving the wall from the chassis to the rack also moves the heat: 72 GPUs are nine XE9680s' worth of fan walls — more than one rack holds at 6U apiece — against a single pumped loop. It is a comparison of cooling per GPU, not a swap a site could make rack for rack. This app is a separate physics model with its own illustrative numbers.",
      "novice": "The same two machines, now running instead of starting up. Seventy-two GPUs is nine boxes' worth of fans — more than a single rack could hold — against one rack cooled by pumped liquid. It is a comparison of what cooling each GPU costs, not two things you could swap. This is a simulator, not a tour, and its numbers are its own."
     }
    }
   ],
   "predict": {
    "q": {
     "standard": "An XE9712 rack brings up 72 GPUs, four to a tray. As the NVLink links train, does the count of GPUs in the NVLink domain climb gradually (4, 8, 12 and so on) or jump?",
     "novice": "A rack has 72 GPUs, four to a tray (a drawer that slides into the rack), that are about to be joined into one group. Do they join a few at a time, or all at once?"
    },
    "options": [
     {
      "standard": "It climbs a tray at a time",
      "novice": "It climbs a few GPUs at a time, tray by tray"
     },
     {
      "standard": "It jumps from 0 to 72 in one step",
      "novice": "It jumps from 0 to 72 all at once"
     },
     {
      "standard": "It stops at 8, one server's worth",
      "novice": "It stops at 8"
     }
    ],
    "answer": 1,
    "reveal": {
     "standard": "It jumps from 0 to 72 in one step, at the phase the twin labels one NVLink domain. The domain is a partition that the fabric manager activates only after every link has trained, so the counter is a membership count, not a tally of trained links. This twin models the rack as a single 72-GPU partition, which is why it never shows a value in between; the failure stop below comes back to that choice.",
     "novice": "All at once. The count is 0 right up until the moment it is 72. The links are tested one by one, but the group is only switched on by the rack's management software once the last link has passed. This model treats the rack as one group of 72, so it never shows a half-joined state."
    },
    "cite": [
     "DellPowerEdgeXE9712/backend/tests/test_engine.py::test_fuse_joins_all_72_gpus_at_once"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "In the XE9680, which comes first: the eight NICs (network cards) joining the fabric, or the NVLink fuse?",
      "novice": "In the eight-GPU box, which happens first: the eight network cards joining the network, or the eight GPUs joining each other?"
     },
     "a": {
      "standard": "The fuse. On the twin's screen the domain reaches 8 at step 5 of 7 while no NIC is up, and the NICs reach 8 at step 6. The domain never grows past 8: NVLink stays inside the box, and Ethernet carries everything beyond it.",
      "novice": "The GPUs join each other first. On the screen the group reaches 8 at step 5 of 7 while no network card is up, and the network cards come up at step 6. The group never grows past 8, because the fast links stop at the edge of the box."
     },
     "cite": [
      "DellPowerEdgeXE9680/backend/tests/test_engine.py::test_the_fuse_is_atomic_and_the_domain_stops_at_eight",
      "DellPowerEdgeXE9680/backend/tests/test_engine.py::test_one_nic_per_gpu_joins_the_fabric_after_the_fuse"
     ]
    },
    {
     "q": {
      "standard": "What does the XE9712 do before any tray boots, and why?",
      "novice": "What does the big rack do before any of its trays of GPUs switch on, and why?"
     },
     "a": {
      "standard": "It primes the coolant loop and verifies leaks and flow on every branch — step 3 of 8 on screen, with the compute trays powering on at step 4. A cold plate with no flow overheats almost at once, so the loop is proven before any silicon draws power. The nominal trace states the check but shows no count; the branches-verified counter (17 or 18 of 18) appears only in the coolant-fault trace further down this page, which is where the number 18 comes from.",
      "novice": "It starts the cooling liquid flowing and checks every branch for leaks and flow — step 3 of 8 on the screen; the computing trays switch on at step 4. (The trays are the drawers of GPUs, not the power shelves at the top of the rack, which came on at step 2.) A chip with no liquid flowing over it overheats almost at once, so the cooling is proven first. The screen does not count the branches here; the counter that does, 18 of 18, shows up in the leak trace further down this page."
     },
     "cite": [
      "DellPowerEdgeXE9712/backend/tests/test_engine.py::test_coolant_flows_before_any_silicon"
     ]
    },
    {
     "q": {
      "standard": "Which stage does playback dwell on longest in each twin, and why do they differ?",
      "novice": "Which step does each model linger on longest, and why are they different?"
     },
     "a": {
      "standard": "XE9680: the eight GPUs waking, which trains the high-bandwidth memory on each of them. XE9712: the NVLink links training over the rack's 5,000 copper cables. Each twin says outright, in the tour beat and in the step's own caption, that its stage is the long one; both screens say only that longer real-world stages stay on screen longer. The weight behind that behaviour is in the trace data rather than on the screen (a cycle cost of 5, a relative weight and not seconds; the choice is illustrative). The XE9680's fuse runs over board traces and needs no cable training.",
      "novice": "In the eight-GPU box it is the step where the GPUs wake and test their own memory. In the rack it is the step where the fast links are tested over thousands of copper cables at the back. The box has no such cables: its GPUs are joined by wiring on a circuit board, so there is nothing to test."
     },
     "cite": [
      "DellPowerEdgeXE9680/backend/tests/test_engine.py::test_gpu_init_is_the_longest_stage",
      "DellPowerEdgeXE9712/backend/tests/test_engine.py::test_fabric_training_is_the_longest_stage"
     ]
    },
    {
     "q": {
      "standard": "In the physics app's Air vs liquid run, what share of electricity goes on cooling for the rack, and for the air-cooled XE9680 beside it?",
      "novice": "In the simulator, what share of the electricity goes on cooling for the liquid-cooled rack, and for the fan-cooled box beside it?"
     },
     "a": {
      "standard": "About 1.4% for the rack (pumps plus the small tray fans) against about 15% for the B200-class XE9680 with its fans at full speed. Both figures count only the cooling inside the enclosure: the rack's 1.4% is its in-rack pump pair, and the facility loop that finally rejects that heat is outside the number, exactly as the room's chiller is outside the box's 15%. Whole-site figures (PUE) narrow the gap to something nearer three than ten. Both figures are the app's estimates.",
      "novice": "About 1.4% for the rack and about 15% for the box. Pumping liquid is far cheaper than blowing enough air, which is the fan cube law from the last module again. Both numbers count only the cooling inside the machine; the building's own chillers and pumps, which take the heat the rest of the way outside, are not in either figure, and counting them narrows the gap a lot. Both numbers are estimates."
     },
     "cite": [
      "PhysicsCompute/backend/tests/test_engine.py::test_both_sides_of_the_overhead_comparison_count_their_fans",
      "PhysicsCompute/backend/tests/test_engine.py::test_liquid_cooling_overhead_beats_air"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellPowerEdgeXE9712",
     "step": 5,
     "field": "gpus_in_domain",
     "value": 0
    },
    {
     "twin": "DellPowerEdgeXE9712",
     "step": 6,
     "field": "gpus_in_domain",
     "value": 72
    },
    {
     "twin": "DellPowerEdgeXE9712",
     "step": 2,
     "field": "phase",
     "value": "coolant"
    },
    {
     "twin": "DellPowerEdgeXE9680",
     "step": 4,
     "field": "gpus_in_domain",
     "value": 8
    },
    {
     "twin": "DellPowerEdgeXE9680",
     "step": 4,
     "field": "nics_up",
     "value": 0
    },
    {
     "twin": "DellPowerEdgeXE9680",
     "step": 5,
     "field": "nics_up",
     "value": 8
    },
    {
     "twin": "DellPowerEdgeXE9712",
     "step": 3,
     "field": "phase",
     "value": "trayboot"
    },
    {
     "twin": "DellPowerEdgeXE9712",
     "step": 5,
     "field": "cycle_cost",
     "value": 5
    },
    {
     "twin": "DellPowerEdgeXE9680",
     "step": 3,
     "field": "cycle_cost",
     "value": 5
    }
   ],
   "lab": {
    "twin": "PhysicsCompute",
    "port": 5205,
    "id": "worst-seat",
    "title": "Keep the worst seat cool",
    "difficulty": 1,
    "label": "Open the lab: Keep the worst seat cool",
    "goal": {
     "standard": "Eight PCIe cards in a warm aisle, each riser breathing air the slots ahead of it have already warmed. Keep all eight cards, deliver the work, and hold the hottest slot under the throttle line for the whole run — the positional throttle order this module watched, now as a thing you have to beat.",
     "novice": "Eight accelerator cards sit in a row, and each one breathes air the cards in front of it have already heated. So the last card is the hottest and slows down first. Keep all eight cards, keep the work coming, and stop that last card from ever getting hot enough to slow down."
    },
    "lever": {
     "standard": "Airflow and inlet temperature move every seat at once; the per-card power dial moves the preheat the downstream seats inherit.",
     "novice": "Two things help every card: more air, or cooler air. A third helps only the cards behind: turning the front cards down a little."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsCompute/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsCompute/backend/tests/test_labs.py::test_there_are_three_labs_one_per_machine"
    ]
   },
   "bridge": {
    "text": {
     "standard": "The XE9712 will not power a tray until its coolant loop has proved itself. The next module is that loop, seen from the cooling side.",
     "novice": "The big rack will not switch on its GPUs until the cooling liquid is flowing. Next, look at the cooling loop itself."
    },
    "next": "M5",
    "also": [
     {
      "module": "N8",
      "text": {
       "standard": "The rack after this one is drawn in the NVIDIA track: the Vera Rubin tray with no cables inside, and the 800 V power path that feeds a megawatt rack.",
       "novice": "The NVIDIA track shows the rack that comes after this one: a shelf with no cables inside, and a new way of bringing in power."
      }
     }
    ]
   },
   "failures": [
    {
     "twin": "DellPowerEdgeXE9712",
     "port": 5181,
     "trace": "poweron",
     "name": {
      "standard": "XE9712: a coolant leak under full load",
      "novice": "XE9712: a coolant leak while the rack is working"
     },
     "scenario": "coolant-fault",
     "at": {
      "kind": "phase",
      "value": "leak"
     },
     "label": "Coolant-fault trace, paused on the leak under load",
     "q": {
      "standard": "The rack is running with all 72 GPUs fused into one NVLink domain, and this site schedules the rack only as a single 72-GPU partition. A cold-plate leak sensor trips on one compute tray and that tray's management controller cuts its four GPUs from the busbar. The other 68 are healthy, powered and cooled. What does the GPUs-in-domain counter read on the next step?",
      "novice": "A rack of 72 GPUs is working as one giant GPU, and this site only ever uses it as one group of 72. One tray of four springs a coolant leak and is switched off. The other 68 are fine. How many GPUs are still joined together as one?"
     },
     "options": [
      {
       "standard": "68: the healthy GPUs carry on as a smaller domain",
       "novice": "68: the healthy ones carry on as a smaller group"
      },
      {
       "standard": "72: the domain rides through it",
       "novice": "72: the group rides through it"
      },
      {
       "standard": "0: the partition ends",
       "novice": "0: the group ends"
      }
     ],
     "answer": 2,
     "a": {
      "standard": "The counter reads 0 while 68 of 72 GPUs stay powered. The twin models one 72-GPU partition, so losing a tray ends it; the job fails on its next access to the lost tray's memory and restarts from its last checkpoint. Power moves first: rack watts fall on the step the sensor trips, and the hottest GPU never exceeds its healthy full-load 70 °C. Earlier in the trace, when 17 of 18 branches verify before GPU init, no GPU is powered at all. That rack-wide hold is the modelled site's one-domain policy, not a hardware interlock: NVIDIA's guide to its partition software (IMEX) no longer requires a full quorum, so a real site can re-form a 68-GPU partition. A tray has no valve of its own; its quick disconnects seal when a technician unseats it. Figures are illustrative.",
      "novice": "Zero. The 72 GPUs were joined as one group, and in this model the group either has all 72 or does not exist, so losing one tray ends it even though 68 GPUs are still switched on. The running job stops and restarts from its last save point. Power drops first: the leaking tray is cut off at once, so the chips never get hotter than normal. A real site could choose to regroup the 68 survivors; this model keeps the rule simple and says so."
     },
     "cite": [
      "DellPowerEdgeXE9712/backend/tests/test_scenarios.py::test_the_domain_is_only_ever_0_or_72_never_68",
      "DellPowerEdgeXE9712/backend/tests/test_scenarios.py::test_power_drops_before_temperature_rises",
      "DellPowerEdgeXE9712/backend/tests/test_scenarios.py::test_no_gpu_draws_power_without_verified_flow",
      "DellPowerEdgeXE9712/backend/tests/test_scenarios.py::test_the_bring_up_hold_is_rack_wide"
     ],
     "pins": [
      {
       "step": 12,
       "field": "gpusInDomain",
       "value": 0
      },
      {
       "step": 12,
       "field": "gpusPowered",
       "value": 68
      },
      {
       "step": 3,
       "field": "branchesVerified",
       "value": 17
      },
      {
       "step": 3,
       "field": "gpusPowered",
       "value": 0
      },
      {
       "agg": "max",
       "field": "gpuTempC",
       "value": 70
      }
     ],
     "how": {
      "standard": "The trace holds two faults. The link lands on the second, the leak under full load, step 13 of 15 on screen. The first is a branch that fails flow verification at bring-up, step 4 of 15; it delays the start rather than preventing it — the tray is isolated and reseated, all 18 branches re-verify at step 7, and the rack is accepting jobs by step 12. Two terms in the question: a cold plate is the liquid-cooled metal block bolted onto a chip, and the busbar is the shared DC power rail running down the back of the rack.",
      "novice": "This trace has two coolant faults in it. The link opens on the second, the leak while the rack is working, which is the one the question asks about. The first is near the start: one branch fails its flow check, the tray is pulled and resealed, and the rack then starts normally — it is delayed, not stopped."
     }
    }
   ],
   "scenarioPins": [
    {
     "twin": "PhysicsCompute",
     "scenario": "air-vs-liquid",
     "step": -1,
     "field": "coolingOverheadPct",
     "value": 1.4,
     "tol": 0.05
    }
   ]
  },
  {
   "id": "M5",
   "title": "Liquid: heat in equals heat out",
   "core": true,
   "idea": {
    "standard": "A cooling loop is a device for making three numbers equal: the heat the IT makes, the heat the rack coolant carries, and the heat the building water takes away. Coordination decides what gives when it cannot.",
    "novice": "Every watt of heat the computers make has to be carried off by the rack's coolant and then handed to the building's water, exactly. When the water can't keep up, something has to slow down, and it matters who decides."
   },
   "prereqs": [
    "M3",
    "M4"
   ],
   "background": {
    "standard": "Air's temperature rise is heat divided by mass flow times heat capacity, and the XE9712 proves coolant flow before it powers silicon. Three parts recur here: a cold plate is the liquid-cooled block bolted to a chip, the CDU (coolant distribution unit) is the pump and heat-exchanger box, and the rear door (eRDHx on the drawing) is a water coil that catches the heat left in the air. Two forms of one law run through this module: how the heat is caught (cold plates plus air equals the IT load) and where it goes next (the IT heat, the rack loop's heat and the building loop's heat are one number).",
    "novice": "From the last two modules: moving heat takes flow, and the big rack starts its liquid before its chips. Three parts come up here. A cold plate is a metal block with liquid running through it, bolted onto a chip. The CDU is the box with the pumps. The rear door (labelled eRDHx on the drawing) is a radiator on the back of the rack that catches whatever heat escapes into the air. One law turns up twice here: how the heat is caught (the part the liquid takes plus the part the air takes is all of it) and where it goes next (what the computers make, what the rack's liquid carries and what the building's water takes away are the same amount)."
   },
   "objectives": [
    {
     "standard": "State the heat balance: heat captured at the cold plates plus heat captured from the air equals the IT load, exactly.",
     "novice": "Say where the heat goes: the part the liquid takes plus the part the air takes always adds up to all the heat the computers make."
    },
    {
     "standard": "Explain why flow is established and verified before any heat arrives.",
     "novice": "Explain why the liquid has to be flowing, and checked, before any computer is switched on."
    },
    {
     "standard": "Compare what a rack controller does on a warm-water day with what happens without one.",
     "novice": "Compare a warm-water day with a controller in charge against one where each group of computers looks after itself."
    }
   ],
   "entries": [
    {
     "twin": "DellIR7000",
     "port": 5182,
     "trace": "thermal",
     "name": "IR7000 liquid-cooled rack",
     "pageTitle": "IR7000 + PowerCool Inside",
     "links": [
      {
       "kind": "tour",
       "id": "heat-balance",
       "label": "Guided tour, at the heat balance",
       "how": {
        "standard": "The link opens the tour at beat 5 of 8, the heat balance. Press Previous once for the beat that says why every branch is checked one by one and which stage is longest, again for the order flow comes in, and on to the first beat for the parts of the loop.",
        "novice": "The link opens the tour in the middle, at beat 5 of 8. Press Previous once to hear why every pipe is checked one at a time, and keep pressing back to the first beat; the earlier beats explain the parts."
       }
      },
      {
       "kind": "phase",
       "value": "verify",
       "label": "Thermal trace, at leak and flow verification",
       "lockedLabel": "Thermal trace, at the stage before any load"
      },
      {
       "kind": "phase",
       "value": "steady",
       "label": "Thermal trace, at steady state"
      }
     ]
    },
    {
     "twin": "PhysicsCDU",
     "port": 5216,
     "name": "Coolant distribution unit physics",
     "pageTitle": "PowerCool CDU Physics Simulator",
     "links": [
      {
       "kind": "scenario",
       "id": "warm-water-day",
       "title": "Warm water day (coordinated)",
       "label": "Warm water day (coordinated)",
       "how": {
        "standard": "The run starts at ×1 and nothing binds for the first thirteen minutes of model time, so pick a faster speed, but pause before t+780 if you want the before reading: at ×60 that moment passes between frames and there is no scrubber. Two things happen. At t+420 s the facility supply steps 17 → 40 °C, the warmest water Dell states the C7000 accepts. The valve opens wide, the coolant supply floats to about 43.3 °C and the silicon stops at about 68.6 °C, well under the controller's 85 °C target, so the cap stays at 100% and heat moved stays at 240 kW. That step is in the run to show the margin, not the event. At t+780 s the facility branch is starved to 17% of its design flow, and this is the one that binds. One thing looks like an event and is not: the facility row reads supply → return, and the valve throttles the water to hold the coolant supply at 32 °C, so the rise floats. A trickle of 17 °C water coming back at 39.5 °C before t+420 is the quiet state. When the run settles, read banks online and heat moved, then run the other scenario and compare.",
        "novice": "The run starts slowly and nothing goes wrong for the first thirteen minutes of model time, so pick a faster speed, but pause before the thirteen-minute mark if you want to read the before figure: at the fastest speed that moment slips past and you cannot go back. Two things happen. Seven minutes in, the building's water jumps from 17 °C to 40 °C. The valve opens all the way and the chips warm to about 69 °C, and that is all, because the controller only steps in at 85 °C. Thirteen minutes in, the building can deliver only about a sixth of the water it promised, and this time something has to give. One thing looks like the event and is not: the building-water row shows the water going in and the same water coming back. At the start the valve lets only a little water through, so it comes back much warmer (17.0 → 39.5 °C), and that is the quiet state. When it settles, read two rows: banks online and heat moved. Then run the other link and compare."
       }
      },
      {
       "kind": "scenario",
       "id": "warm-water-panic",
       "title": "Warm water day (panic)",
       "label": {
        "standard": "Warm water day (panic): the uncoordinated run",
        "novice": "Warm water day (panic): each group for itself"
       }
      }
     ],
     "note": {
      "standard": "IR7000 showed the balance holding when everything works. This simulator takes a different, newer CDU (the PowerCool C7000, 220 kW class) with its own illustrative constants and six tray banks, so its flows and kilowatts do not match the IR7000 twin's. What it adds is the thermodynamics of the building-water side, which the IR7000 draws but never measures: the facility loop's own flow and temperature rise, the heat exchanger's toll between the two loops (a counterflow exchanger with about a 3 K approach at its rating), and a rack controller (the IRC) that decides what gives when the water cannot carry the heat. Only one kilowatt figure is on screen, heat moved; the two loops appear as a flow and a temperature rise each, and Explain mode in the top bar writes out the rule tying all three together.",
      "novice": "The CDU is the pump-and-heat-exchanger box from the rack you just toured. This simulator looks inside a newer one, and its numbers are its own, so they will not match the first model's. What is new is the building's water measured rather than just drawn — how much of it is flowing and how much warmer it leaves — and a controller that decides who slows down when that water gets too warm. Only one reading is in kilowatts (heat moved); each liquid shows instead as a flow and a temperature rise. Explain mode, at the top of the page, says in words how the three fit together."
     }
    }
   ],
   "predict": {
    "q": {
     "standard": "Building water climbs from 17 °C to 40 °C and is absorbed. Then the facility branch is starved to 17% of its design flow, and the loop needs about a sixth of the rack's load (about 42 of 240 kW) shed to carry what is left. In the run with no coordination, where each bank of trays protects only itself, how much does the rack actually shed?",
     "novice": "The building's water warms from 17 °C to 40 °C, and the rack copes. Then the building can send only about a sixth of the water it promised. To cope with that, the rack has to give up about a sixth of its work. In the version where each group of computers looks after only itself, how much work does the rack actually lose?"
    },
    "options": [
     "About a sixth, what the starved water required",
     "About half, far more than the starved water required",
     "Nothing, they ride it out"
    ],
    "answer": 1,
    "reveal": {
     "standard": "About half. Both runs first take the step to 40 °C water and ride it out: the valve opens wide, the silicon stops at about 68.6 °C, well under the controller's 85 °C target, and nothing is shed. Warm water alone does not bind in this model. The starved branch does. The coordinated run caps every bank to about 83%, keeps all six online and settles near 198 kW, about 42 kW shed. The uncoordinated run trips three of six banks, five seconds apart (t=970, 975 and 980), and settles at 120 kW: half the work, where about a sixth was all the starved water demanded. The loop's 200 litres stay hot after the first trip and the starved exchanger drains them slowly, so the survivors stay over the trip line and the trips cascade. By the end the coordinated run has delivered about 127 kWh against about 103. Read the size of that gap as the model's worst case rather than a measurement: in this simulator a bank is either at full speed or tripped off, and the app's own footnote says real trays slow their clocks before a hard trip. Its event log adds that all six banks share one silicon reading here, with trip timers staggered five seconds apart, so bank 1 always goes first. Figures are the app's estimates. An earlier version of this model had a heat exchanger with a 31 K approach, about ten times what real units run, and tripped on warm water alone; with a realistic exchanger the lesson needs a starved water supply to appear.",
     "novice": "About half. The jump to 40 °C water costs nothing in either version: the chips warm to about 69 °C but stay well under the controller's limit. The shortage of water is what matters. With a controller, everyone slows a little (to about 83%), nothing shuts down, and all six groups stay on. Without one, three of the six shut off one after the other and half the work is lost, when slowing down by about a sixth would have been enough. Two cautions the app itself gives: in this model a group is either at full speed or off, while real computers slow themselves down first, and the order the groups fail in is set by the model rather than worked out, so treat the gap as the worst case and the lesson as the shape."
    },
    "cite": [
     "PhysicsCDU/backend/tests/test_engine.py::test_acceptance_warm_water_day_coordinated_sheds_gracefully",
     "PhysicsCDU/backend/tests/test_engine.py::test_acceptance_warm_water_day_uncoordinated_cascades"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "At IR7000 steady state, what share of the 264 kW is captured directly at the cold plates, and where does the rest go?",
      "novice": "When the rack is running flat out at 264 kW, how much of the heat does the liquid on the chips take, and where does the rest go?"
     },
     "a": {
      "standard": "240 kW, about 91%, at the cold plates. The other 24 kW goes into the air, where the rear-door coil captures it into the same loop, so all 264 kW ends up in facility water. The two terms sum exactly on every step.",
      "novice": "240 kW, about 91%. The other 24 kW escapes into the air, and the radiator in the rear door catches it, so in the end all of it leaves in the building's water. The two parts always add up exactly."
     },
     "cite": [
      "DellIR7000/backend/tests/test_engine.py::test_heat_balance_holds_on_every_step",
      "DellIR7000/backend/tests/test_engine.py::test_liquid_carries_the_overwhelming_share"
     ]
    },
    {
     "q": {
      "standard": "Why is coolant already flowing at 80 L/min while the IT load is still zero?",
      "novice": "Why is the liquid already flowing (80 litres a minute) while the computers are still switched off?"
     },
     "a": {
      "standard": "Because the loop is proven before it is loaded. The pumps run and every branch is leak- and flow-verified with no heat present, since a cold plate without flow overheats almost at once and a blocked branch hides inside a whole-rack flow reading. Only then may the payload power on; the trace asserts flow above zero strictly before the first IT watt.",
      "novice": "Because the loop must prove it can carry heat away before any computer is allowed to make heat. A chip with no liquid flowing overheats in seconds, and one blocked branch would cook one server while the total flow still looked fine. So every branch is checked first, with nothing switched on."
     },
     "cite": [
      "DellIR7000/backend/tests/test_engine.py::test_flow_before_heat"
     ]
    },
    {
     "q": {
      "standard": "Which IR7000 stage does playback dwell on longest?",
      "novice": "Which step does the rack model linger on longest?"
     },
     "a": {
      "standard": "Leak and flow verification, the per-branch check. The page itself only says the stage dwells longest; the multiplier is in the trace, where it carries a cycle cost of 5 against a normal step's 1 — a relative weight, not seconds, and not a readout on screen.",
      "novice": "The leak and flow check, because every branch is tested one by one. The page tells you it stays on screen longer than the others, but not by how much: the model's own data holds that number, and it is five times a normal step."
     },
     "cite": [
      "DellIR7000/backend/tests/test_engine.py::test_verification_is_the_longest_stage"
     ]
    },
    {
     "q": {
      "standard": "In the CDU simulator, which three quantities are equal once the loop has settled, and what closes the gap while it has not?",
      "novice": "In the CDU simulator, which three amounts of heat match once things have settled down?"
     },
     "a": {
      "standard": "The IT heat, the heat the secondary (rack) loop carries, and the heat the primary (facility) loop takes away. Each loop's figure is its flow times the coolant's heat capacity times its temperature rise, and the instruments show both pairs — but they hold the identity in different ways: the rack loop runs at a fixed 340 L/min and lets its rise move, while a valve on the facility side throttles the water to hold the coolant supply at its 32 °C setpoint, so both the facility flow and its rise float. Throttled, a trickle of water leaves 20 K or more warmer; the valve's position is the spare capacity. While the loop is warming or cooling, the exchanger's heat and the IT heat differ by exactly the heat going into or out of the loop's stored inventory, and the simulator checks that sum on every tick.",
      "novice": "The heat the computers make, the heat the rack's liquid carries, and the heat the building's water takes away. Each liquid's share is how fast it flows times how much warmer it comes back. The two behave differently on screen: the rack's liquid flows at a steady rate and comes back hotter or cooler, while a valve lets in just enough building water to keep the liquid going to the rack at 32 °C. With the valve nearly shut, a small amount of building water comes back much warmer, so both its flow and its temperatures move. How far the valve is open tells you how much spare cooling is left. While the liquid is still warming up or cooling down, the difference is heat being stored in it, and the simulator checks that every second."
     },
     "cite": [
      "PhysicsCDU/backend/tests/test_engine.py::test_heat_balance_both_loops_every_tick"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellIR7000",
     "step": 7,
     "field": "it_load_watts",
     "value": 264000
    },
    {
     "twin": "DellIR7000",
     "step": 7,
     "field": "liquid_watts",
     "value": 240000
    },
    {
     "twin": "DellIR7000",
     "step": 2,
     "field": "it_load_watts",
     "value": 0
    },
    {
     "twin": "DellIR7000",
     "step": 2,
     "field": "flow_lpm",
     "value": 80
    },
    {
     "twin": "DellIR7000",
     "step": 3,
     "field": "cycle_cost",
     "value": 5
    },
    {
     "twin": "DellIR7000",
     "step": 7,
     "field": "air_watts",
     "value": 24000
    }
   ],
   "lab": {
    "twin": "PhysicsCDU",
    "port": 5216,
    "id": "full-rack-lean-pumps",
    "title": "Full rack, leanest pumps",
    "difficulty": 1,
    "label": "Open the lab: Full rack, leanest pumps",
    "goal": {
     "standard": "A full rack on 40 °C water through a badly fouled exchanger, against a CDU already wide open: run every bank flat out with no capping and the silicon under the target, then spend as little pump power as you can doing it. The heat identity from this module is what makes it a real trade — the load is pinned by the work floor, so flow is the only free variable left.",
     "novice": "The rack is full, the building's water is a warm 40 °C, the plates in the heat exchanger are very dirty, and the cooling unit is already doing all it can. Keep all the banks running at full speed, with the chips cool enough that nothing gets slowed down — and then use as little electricity in the pumps as you can. Because the heat has to go somewhere, the only thing you can really change is how fast the coolant moves."
    },
    "lever": {
     "standard": "Pump power goes with speed cubed, so the last few litres a minute are the expensive ones; the approach temperature and half the loop rise are what buying them fixes.",
     "novice": "Pumps get expensive very fast: twice the speed costs about eight times the electricity. So find the slowest flow that still keeps the chips cool enough."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsCDU/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsCDU/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "failures": [
    {
     "twin": "DellIR7000",
     "port": 5182,
     "trace": "thermal",
     "name": {
      "standard": "IR7000: a branch leak at full load",
      "novice": "IR7000: a coolant drip while the rack is working"
     },
     "scenario": "branch-leak",
     "at": {
      "kind": "phase",
      "value": "respond"
     },
     "label": "Branch-leak trace, paused on the first response",
     "q": {
      "standard": "At 264 kW a rope sensor under bay 3 gets wet. The bay's power is cut first and the pumps keep coolant moving through its plates before the branch valves close. The bay's 66 kW of load is gone. What does the cold-plate (liquid) figure read at that instant?",
      "novice": "A drip is found under one of four bays. Its electricity is switched off first, while the liquid keeps flowing through its warm metal plates. At that very moment, has the amount of heat going into the liquid from the plates dropped?"
     },
     "options": [
      {
       "standard": "240 kW: it has not moved yet, because the warm plates are still giving up 60 kW",
       "novice": "No: the warm plates are still handing their heat to the liquid"
      },
      {
       "standard": "180 kW: it falls with the bay's load",
       "novice": "Yes: it falls at once, along with the electricity"
      },
      {
       "standard": "0 kW: the leak has stopped the loop",
       "novice": "It drops to nothing, because the leak stops the liquid"
      }
     ],
     "answer": 0,
     "a": {
      "standard": "240 kW, with the rack's load already down to 198 kW. The difference is heat coming back out of bay 3's plates, shown as stored heat of minus 60 kW: 240 + 18 - 60 = 198. That is why the pumps keep running: the plates only cool from their 55 °C. Thirty seconds later they are at 40.1 °C and the valves close. Toggle to valves-first and the same 60 kW has nowhere to go: at an estimated 26 kJ/K the plates rise about 2.3 K a second and a 25 K margin lasts 10.8 s. The price of power-first is 0.79 L of lost coolant against 0.54 L. All thermal constants are estimates, and nothing read says which order Dell's controller uses.",
      "novice": "No. The chips stop making heat at once, but the metal plates are still warm, and the flowing liquid takes that warmth away. So the plates only get cooler. If the liquid were shut off first instead, the heat would pile up in the metal and the computers would have to stop themselves about 11 seconds later. The price of the safer order is a little more liquid on the floor. The temperatures and times are estimates made for this example."
     },
     "cite": [
      "DellIR7000/backend/tests/test_scenarios.py::test_books_balance_with_stored_heat_in_integers",
      "DellIR7000/backend/tests/test_scenarios.py::test_power_first_never_exceeds_the_steady_plate_temperature",
      "DellIR7000/backend/tests/test_scenarios.py::test_valve_first_trips_after_margin_times_capacity_over_power"
     ],
     "pins": [
      {
       "step": 2,
       "field": "liquidWatts",
       "value": 240000
      },
      {
       "step": 2,
       "field": "itLoadWatts",
       "value": 198000
      },
      {
       "step": 2,
       "field": "storedWatts",
       "value": -60000
      },
      {
       "step": 2,
       "field": "airWatts",
       "value": 18000
      },
      {
       "step": 3,
       "field": "bayPlateC",
       "value": 40.1
      },
      {
       "step": 4,
       "field": "coolantLostL",
       "value": 0.79
      },
      {
       "agg": "max",
       "field": "bayPlateC",
       "value": 55.0
      }
     ],
     "how": {
      "standard": "The link opens on the power-first order, step 3 of 5. The Scenario panel switches to closing the valves first.",
      "novice": "The page opens with the electricity switched off first. A button lets you try the other order."
     }
    }
   ],
   "bridge": {
    "text": {
     "standard": "The rack is powered, fused and cooled, and now it wants data. The next module starts with the arithmetic every storage system pays.",
     "novice": "The machines are on and cool. Now they need data. Next: what it really costs to save something to disk."
    },
    "next": "M6"
   },
   "scenarioPins": [
    {
     "twin": "PhysicsCDU",
     "scenario": "warm-water-day",
     "step": -1,
     "field": "groupsOnline",
     "value": 6
    },
    {
     "twin": "PhysicsCDU",
     "scenario": "warm-water-day",
     "step": -1,
     "field": "heatRemovedKw",
     "value": 198
    },
    {
     "twin": "PhysicsCDU",
     "scenario": "warm-water-panic",
     "step": -1,
     "field": "trips",
     "value": 3
    },
    {
     "twin": "PhysicsCDU",
     "scenario": "warm-water-panic",
     "step": -1,
     "field": "heatRemovedKw",
     "value": 120
    }
   ]
  },
  {
   "id": "M6",
   "title": "Storage arithmetic and the mirrored ack",
   "core": true,
   "idea": {
    "standard": "Every write costs more than one write, and a write the array has acknowledged (acked) already lives in two places.",
    "novice": "Saving one piece of data makes the disks do several jobs. And when the storage answers \"saved\" (the acknowledgement, or ack), the data is already kept in two places in case one fails."
   },
   "prereqs": [],
   "background": {
    "standard": "A drive can fail, so arrays keep redundancy. RAID 10 keeps two full copies of everything, so a write goes to both. RAID 5 and RAID 6 keep one copy plus one or two blocks of parity, check data from which a lost drive can be recomputed. Parity cannot be derived from the new data alone, so a write that touches only part of a stripe is a read-modify-write: read the old data and the old parity, then write the new data and the new parity back.",
    "novice": "A disk can fail, so storage keeps extra information to rebuild from. RAID 10 keeps two full copies of everything, so one save writes twice. RAID 6 keeps one copy plus two pieces of check data (parity). To work out the new check data it first has to read back the old data and the old check data, then write the new data and both new pieces. RAID 5 is the same with one piece instead of two."
   },
   "objectives": [
    {
     "standard": "Compute the RAID write penalty: the backend disk I/Os one host write costs.",
     "novice": "Work out how many disk jobs one save costs."
    },
    {
     "standard": "Explain why the write acknowledgement comes from the NVRAM write cache, not from the capacity SSDs.",
     "novice": "Say why the array can answer \"saved\" before the data reaches the main drives."
    },
    {
     "standard": "Say what two controller nodes share while they boot, and what they share once they serve I/O.",
     "novice": "Say what the two halves of the array share while they start up, and what they share once they are working."
    }
   ],
   "entries": [
    {
     "twin": "PhysicsME5",
     "port": 5214,
     "pageTitle": "PowerVault ME5 RAID Physics Simulator",
     "name": "PowerVault ME5 RAID physics",
     "links": [
      {
       "kind": "scenario",
       "id": "write-penalty",
       "title": "RAID write penalty",
       "label": "RAID write penalty",
       "how": {
        "standard": "The run is a saturating 8 KB pure-write load on RAID 10. Turn on Explain mode in the header first: the served IOPS read differently under the two layouts, but the backend disk I/O does not, and only the Explain card shows why — it spells the ledger out as 4.08k disk = 0.00k × 1 + 2.04k × 2. Note the read / write served IOPS, then change RAID level to RAID 6 in the Build panel and compare both numbers.",
        "novice": "The disks are as busy as they can be, doing only small saves, protected the RAID 10 way. Turn on Explain mode in the strip at the top first — without it the disks look equally busy either way, which is true and is not the point. With it on, the panel shows the sum behind the number. Note the write number, then change RAID level to RAID 6 in the Build panel and read it again."
       }
      },
      {
       "kind": "scenario",
       "id": "second-failure",
       "title": "Second failure, mid-rebuild",
       "label": "Second failure, mid-rebuild",
       "how": {
        "standard": "RAID 6 on 20 TB drives: one drive fails, then a second fails inside the rebuild window. Change RAID level to RAID 5 and run it again.",
        "novice": "One disk fails, then a second one fails while the first is still being rebuilt. Watch whether the data survives, then change RAID level to RAID 5 and run it again."
       }
      },
      {
       "kind": "scenario",
       "id": "controller-failover",
       "title": "Lose a controller",
       "label": "Lose a controller",
       "how": {
        "standard": "On the ME5 the write cache lives inside each controller, mirrored to its partner. While both controllers run, a write is acknowledged from that cache (write-back). Kill one and the cache has no mirror, so the survivor falls back to write-through and every write waits for the drives. Watch the enclosure map (the survivor's cache turns to write-through, the dead controller's cache reads failed, the banner goes to DEGRADED) and the two latency figures: writes go from 0.3 to 30.19 ms, reads only from 29.69 to 30.19 ms. The 0.3 ms acknowledgement is the model's estimate, and it claims no write coalescing. The failure stop below asks the same question of PowerStore.",
        "novice": "This small array keeps its fast save area inside each controller, copied to the other one. While both work, a save is confirmed as soon as that area holds it. When one controller dies there is no second copy, so the survivor stops using the fast area and waits for the disks on every save (write-through). Watch the map: the surviving controller's cache is labelled write-through, the dead one's is labelled failed, and the header says DEGRADED. The waiting time for a save jumps from 0.3 to 30.19 ms, while the wait for a read hardly moves, 29.69 to 30.19 ms. The 0.3 ms is the model's own estimate. Remember this for the question at the end."
       }
      }
     ],
     "note": {
      "standard": "First, the cost of a write on plain disks, with nothing else in the way.",
      "novice": "First: what one save costs on plain disks."
     }
    },
    {
     "twin": "DellPowerStore",
     "port": 5175,
     "pageTitle": "PowerStore Inside",
     "trace": "poweron",
     "name": "PowerStore power-on",
     "links": [
      {
       "kind": "tour",
       "id": "mirrored-ack",
       "label": "Guided tour, at the mirrored acknowledgement"
      },
      {
       "kind": "step",
       "value": 7,
       "expectPhase": "drives",
       "label": "Power-on trace, as the NVRAM write cache initializes",
       "how": {
        "standard": "The link counts steps from zero, so it lands on what the twin's Telemetry panel calls step 8 / 14. The answers below use the screen's numbering.",
        "novice": "The model counts its steps from one, and the answers below use the numbers on its screen."
       }
      },
      {
       "kind": "step",
       "value": 5,
       "expectPhase": "boot",
       "label": "Power-on trace, at the PowerStoreOS boot",
       "how": {
        "standard": "Screen step 6 / 14, the one the third check asks about. Compare its elapsed clock with the step before it, and watch how long Run dwells here.",
        "novice": "The screen calls this one 6 of 14, and the last question asks about it. Look at the clock on this step and on the one before it, and notice how long Run stays here."
       }
      }
     ],
     "note": {
      "standard": "Then, how a larger array acknowledges a write before paying that cost. PowerStore has no fixed RAID groups (its resiliency engine spreads parity across the drives), so the ME5's penalty arithmetic is not repeated here. What this twin shows is where the write cache physically sits. Read step 8 closely and work out for yourself what follows from it; the failure stop below asks exactly that.",
      "novice": "Then: how a bigger array can say \"saved\" before paying that cost. This one keeps its fast save area on special drives (NVRAM) rather than ordinary memory. The screen's step 8 shows where those drives sit. Work out what that means before the question at the end asks you."
     }
    }
   ],
   "predict": {
    "q": {
     "standard": "Same drives, saturating, 8 KB writes and nothing else. RAID 10 against RAID 6: how far apart are the served write IOPS?",
     "novice": "Two ways of protecting the same disks. The disks are as busy as they can be, doing only small saves (8 KB each). How much faster does the first way (RAID 10) save than the second (RAID 6)?"
    },
    "options": [
     "About the same",
     "About 1.5 times",
     "Exactly 3 times",
     "About 6 times"
    ],
    "answer": 2,
    "reveal": {
     "standard": "Exactly 3×. RAID 10 costs 2 backend I/Os per write (one to each copy). RAID 6 costs 6: read the old data and both parity blocks, then write all three back. On screen the served writes read 2.04k on RAID 10 and 0.68k on RAID 6 (illustrative drives). With reads in the mix the gap narrows, because a read costs one I/O at either level — the twin measures about 2.6× at a 30% read share. The ×6 is the partial-stripe price, which is what small writes pay. A write large enough to fill a whole stripe computes its parity from the new data and skips the reads, so sequential streams cost far less; PhysicsME5 carries one penalty per RAID level and lists stripe geometry among the things it does not model.",
     "novice": "Three times. Each save costs RAID 10 two disk jobs, one for each copy. It costs RAID 6 six: read the old data and both pieces of check data, then write all three back. On the screen the writes read 2.04k against 0.68k. Six is the price of small saves. A save big enough to fill a whole stripe works out its check data from the new data and skips the reading, so long streams cost much less than six — the model keeps one number per RAID level and says so."
    },
    "cite": [
     "PhysicsME5/backend/tests/test_engine.py::test_write_penalty_ratio_r10_vs_r6"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "A second drive fails mid-rebuild. Which survives, RAID 5 or RAID 6?",
      "novice": "A second disk fails while the first is still being rebuilt. Which survives, RAID 5 or RAID 6?"
     },
     "a": {
      "standard": "RAID 6. It carries two parity blocks, so it can lose a second drive inside the rebuild window. RAID 5 carries one, and the same event loses the data.",
      "novice": "RAID 6. It keeps two pieces of check data, so it can rebuild with two disks missing. RAID 5 keeps one, and the same second failure loses the data."
     },
     "cite": [
      "PhysicsME5/backend/tests/test_engine.py::test_second_failure_mid_rebuild_r6_survives_r5_does_not"
     ]
    },
    {
     "q": {
      "standard": "While PowerStore powers up and boots, what state do the two nodes share?",
      "novice": "While the array powers up and boots, does anything on node A ever light up without the matching part on node B? What do the two halves know about each other at that point?"
     },
     "a": {
      "standard": "No cluster state at all. Each node boots independently, off its own flash and its own copy of the operating system, and in the twin nothing crosses between them until the cluster phase — its step 9 is where the nodes find each other. The twin draws them in step: at every power and boot step, whatever lights on node A lights on node B. That symmetry is a modelling choice the twin tests, and so is the clean separation before step 9; a shipping PowerStore has a midplane and a service path, so the hardware is less isolated than the trace draws it. Once they serve I/O the picture reverses: the two nodes share the dual-ported drive bay, and with it the NVRAM write cache every acknowledged write is committed to. Nothing shared while booting, the cache shared while running — that contrast is what the failure stop below turns on.",
      "novice": "No: PSU A lights with PSU B, Fans A with Fans B, every time. The two halves are identical and start side by side, and in this model nothing passes between them yet. They find each other later, at the step called Nodes find each other. Once they are working the answer changes: they share the drive bay, and with it the fast save area that every confirmed save is written to. Nothing shared while starting, the save area shared while running."
     },
     "cite": [
      "DellPowerStore/backend/tests/test_engine.py::test_dual_node_bring_up_is_symmetric"
     ]
    },
    {
     "q": {
      "standard": "Which PowerStore stage is longest, and how can you tell from the screen?",
      "novice": "Which step of the array's start-up is the longest, and how can you tell from the screen?"
     },
     "a": {
      "standard": "PowerStoreOS loads on both nodes, step 6 of 14 on screen. Its text says it is the longest single stage, the elapsed clock jumps from t+40 s to t+150 s across it, and Run dwells there about four times longer than on a normal step (a cycle cost of 4 in the trace, a relative weight and not seconds).",
      "novice": "PowerStoreOS loads on both nodes, step 6 of 14. The text says so, the clock jumps from 40 seconds to 150 seconds on that one step, and Run lingers there."
     },
     "cite": [
      "DellPowerStore/backend/tests/test_engine.py::test_powerstoreos_boot_is_the_longest_stage"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellPowerStore",
     "step": 5,
     "field": "cycle_cost",
     "value": 4
    },
    {
     "twin": "DellPowerStore",
     "step": 7,
     "field": "phase",
     "value": "drives"
    },
    {
     "twin": "DellPowerStore",
     "step": 4,
     "field": "elapsed_seconds",
     "value": 40
    },
    {
     "twin": "DellPowerStore",
     "step": 5,
     "field": "elapsed_seconds",
     "value": 150
    }
   ],
   "lab": {
    "twin": "PhysicsME5",
    "port": 5214,
    "id": "pay-the-write-tax",
    "title": "Pay the write tax",
    "difficulty": 1,
    "label": "Open the lab: Pay the write tax",
    "goal": {
     "standard": "A write-heavy load on spinning drives, where the RAID write penalty this module measured sets the price of every save. Serve the write rate without saturating, inside the latency ceiling, keeping a hot spare — and then keep as many usable terabytes as you can.",
     "novice": "Lots of saving, on ordinary spinning disks. Every save costs extra disk work, and how much extra depends on the protection scheme you chose. Handle the saving without the disks falling behind, keep a spare drive ready, and still end up with as much usable space as possible."
    },
    "lever": {
     "standard": "The protection level sets the write penalty and the capacity overhead in opposite directions; drive count and type move the ceiling under both.",
     "novice": "The protection choice is the whole puzzle: the cheap-on-space options cost the most per save, and the fast-on-saves options cost the most space."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsME5/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsME5/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "PowerStore puts two controllers in front of the drives, and every byte passes through one of them. The next module is about what happens when you delete that controller.",
     "novice": "This storage has two brains in front of its disks, and all data goes through them. Next: storage designs that get rid of that middle layer."
    },
    "next": "M7"
   },
   "failures": [
    {
     "twin": "DellPowerStore",
     "port": 5175,
     "trace": "poweron",
     "name": "PowerStore: node A dies under load",
     "scenario": "node-loss-failover",
     "at": {
      "kind": "phase",
      "value": "degraded"
     },
     "label": "Node-loss trace, paused with node B serving alone",
     "q": {
      "standard": "On the ME5 you watched a controller die and the survivor fall back to write-through, because its write cache lived in the controllers and lost its mirror. A PowerStore with NVRAM drives (any model from the 1000 to the 9200) is serving I/O from both nodes when node A dies. While node B runs alone, does this array fall back to write-through too? And how many acknowledged writes are lost?",
      "novice": "On the small array, losing a controller forced the survivor to stop using its fast save area and wait for the disks (write-through). This bigger array has two controllers sharing the work, and one dies. Does the survivor have to do the same? And how many saves that it had already confirmed to a server are lost?"
     },
     "options": [
      "Yes, write-through; zero lost",
      "No, writes stay mirrored; zero lost",
      "No, writes stay mirrored; the in-flight cache on node A is lost"
     ],
     "answer": 1,
     "a": {
      "standard": "No, and zero. On these models the write cache is not memory inside a node. It is the four NVRAM drives in the shared, dual-ported front bay, worked as mirrored pairs, and the host is acknowledged only after the write is on both drives of a pair — so node B keeps committing every write to two devices exactly as before. The third option describes a node-DRAM cache, which is not what these models have: there is no in-flight buffer inside node A to lose, because the protected copy never lived there. Each node's battery backup unit (the BBU, a battery that holds the array up just long enough to finish writing) powers one drive of every pair, so vaulting — flushing the cache to non-volatile flash on a power loss — still has power on both halves. What the array loses is headroom and controller redundancy: node B goes from 45% to 90% busy (illustrative), which is why the sizing rule is to keep each node under about half load. I/O dips at the fault and is back to full rate before the degraded phase. The entry PowerStore 500 has no NVRAM drives and caches writes in node DRAM, so this answer does not describe it.",
      "novice": "No, and none. On these models the fast write area is not inside either controller. It is four special drives in the shared drive bay that both controllers can reach, kept in mirrored pairs, and a save is only confirmed once it is on both drives of a pair. So the surviving controller carries on exactly as before. The third answer describes a fast area held in the controller's own memory; these models do not have one, so there is nothing inside the dead controller to lose. What the survivor loses is spare capacity: it goes from about half busy to about 90% busy (illustrative numbers), and a second failure would now be an outage. The smallest model, the PowerStore 500, is built differently and this does not apply to it."
     },
     "cite": [
      "DellPowerStore/backend/tests/test_failover.py::test_writes_stay_mirrored_while_single_node",
      "DellPowerStore/backend/tests/test_failover.py::test_no_acknowledged_write_is_ever_lost",
      "DellPowerStore/backend/tests/test_failover.py::test_the_survivor_pays_in_headroom",
      "DellPowerStore/backend/tests/test_failover.py::test_the_nvram_claim_is_scoped_to_models_that_have_nvram"
     ],
     "pins": [
      {
       "step": 0,
       "field": "nodeBLoadPercent",
       "value": 45
      },
      {
       "step": 4,
       "field": "nodeBLoadPercent",
       "value": 90
      },
      {
       "step": 4,
       "field": "writesMirrored",
       "value": true
      },
      {
       "agg": "max",
       "field": "ackedWritesLost",
       "value": 0
      },
      {
       "step": 4,
       "field": "ioPercent",
       "value": 100
      }
     ]
    }
   ],
   "scenarioPins": [
    {
     "twin": "PhysicsME5",
     "scenario": "write-penalty",
     "step": -1,
     "field": "servedWriteKiops",
     "value": 2.04,
     "tol": 0.005
    },
    {
     "twin": "PhysicsME5",
     "scenario": "write-penalty",
     "step": -1,
     "field": "servedWriteKiops",
     "value": 0.68,
     "tol": 0.005,
     "patch": {
      "config": {
       "raidLevel": "6"
      }
     }
    }
   ]
  },
  {
   "id": "M7",
   "title": "Deleting the controller",
   "core": true,
   "idea": {
    "standard": "Scale-out storage removes one thing — the controller in every byte's path, the volume, or the metadata lookup on every read — and the whole design follows from what it removed.",
    "novice": "Big storage systems get simpler by removing one piece: the middleman, the fixed-size box, or the lookup on every read. Each design follows from what it removed."
   },
   "prereqs": [
    "M6"
   ],
   "background": {
    "standard": "A classic array puts a controller in the path of every byte and cuts its capacity into volumes, the fixed containers a host mounts. When a device dies, the array rebuilds what it held. Each twin in this module deletes one of those three things.",
    "novice": "In an ordinary storage system every piece of data passes through one special computer, the controller, and the space is cut into fixed containers called volumes. When a disk dies, the system has to recreate what was on it: a rebuild. Each system in this module throws one of those three things away."
   },
   "objectives": [
    {
     "standard": "Explain why a rebuild gets faster as a scale-out pool grows, and where that stops being true.",
     "novice": "Say why a repair gets quicker as the group of servers grows, and why that cannot go on for ever."
    },
    {
     "standard": "Say what having no volumes means for growth.",
     "novice": "Say what it means for growing a system that its space is never cut into fixed containers."
    },
    {
     "standard": "Explain why the metadata server leaves the data path once the layout is granted.",
     "novice": "Say why the server that knows where everything is stops being involved once a read has started."
    }
   ],
   "entries": [
    {
     "twin": "DellPowerFlex",
     "port": 5189,
     "trace": "cluster",
     "pageTitle": "Dell PowerFlex Inside",
     "name": "PowerFlex software-defined storage",
     "links": [
      {
       "kind": "tour",
       "id": "no-controller",
       "label": "Guided tour, at the missing controller"
      },
      {
       "kind": "tour",
       "id": "every-survivor-rebuilds",
       "label": "Guided tour, as every survivor rebuilds"
      },
      {
       "kind": "phase",
       "value": "rebuild",
       "label": "Cluster trace, at the rebuild",
       "how": {
        "standard": "The link lands on the rebuild step. Read rebuild participants against nodes online, then press Step twice and watch client I/O through protection restored and steady state.",
        "novice": "The link opens at the repair. Compare how many servers are repairing with how many are still running, then press Step twice and watch the client speed number."
       }
      }
     ],
     "note": {
      "standard": "First, the controller deleted: shared block storage assembled out of ordinary servers' local drives.",
      "novice": "First, the middleman removed: shared storage built out of ordinary servers and the disks already inside them."
     }
    },
    {
     "twin": "DellPowerScale",
     "port": 5196,
     "trace": "namespace",
     "pageTitle": "Dell PowerScale Inside",
     "name": "PowerScale scale-out NAS",
     "links": [
      {
       "kind": "tour",
       "id": "add-a-node",
       "label": "Guided tour, as a node is added"
      },
      {
       "kind": "phase",
       "value": "addnode",
       "label": "Namespace trace, at add node",
       "how": {
        "standard": "Read capacity, used percent and migrations required on this one step, then step on through the rebalance and watch which of the three moves.",
        "novice": "On this one step, read how much space there is, how full it is, and how much data an administrator has to move. Then keep stepping and see which of the three changes."
       }
      }
     ],
     "note": {
      "standard": "Then the volume deleted: one file system over every node, so growth is adding a node rather than planning a migration.",
      "novice": "Then the fixed containers removed: one big pool of files spread over every server, so growing it means adding a server rather than planning a move."
     }
    },
    {
     "twin": "DellExascale",
     "port": 5184,
     "trace": "datapath",
     "pageTitle": "Exascale + Lightning Inside",
     "name": "Exascale parallel storage",
     "links": [
      {
       "kind": "tour",
       "id": "metadata-leaves",
       "label": "Guided tour, as metadata leaves the path"
      },
      {
       "kind": "phase",
       "value": "layout",
       "label": "Data-path trace, at the layout",
       "how": {
        "standard": "The metadata server is lit here, and this is the last step at which it is. Note which blocks are dark, then open the next link.",
        "novice": "The server that keeps track of where the pieces are is working here, and this is the last moment it does. Note which blocks are dark, then open the next link."
       }
      },
      {
       "kind": "phase",
       "value": "feed",
       "label": "Data-path trace, at full feed",
       "how": {
        "standard": "All four drawn data servers stream at once and the metadata row reads \"no — bypassed\". The gauge is in terabits; the step text converts it.",
        "novice": "All four storage servers are feeding at the same time, and the row for the map server says it is no longer involved. The gauge counts in terabits and the text underneath turns that into terabytes."
       }
      }
     ],
     "note": {
      "standard": "Last, the lookup deleted from the bulk path — not from the design. A client asks the metadata server once, at open, takes a layout, and reads its stripes straight from every data server named in it. The file system underneath is the scale-out NAS you just saw.",
      "novice": "Last, the lookup on every read removed. A computer asks one server a single question — where are the pieces of this file? — and then reads from all the storage servers at the same time, without asking again. The storage underneath is the same kind you just looked at."
     }
    },
    {
     "twin": "PhysicsStorage",
     "port": 5206,
     "pageTitle": "Storage Platforms &middot; Capacity &amp; Performance Simulator",
     "name": "Storage physics",
     "links": [
      {
       "kind": "scenario",
       "id": "scale-out-rebuild",
       "title": "Scale-up vs scale-out rebuild",
       "label": "Scale-up vs scale-out rebuild",
       "how": {
        "standard": "The preset is a 20-node PowerScale and the scenario fails a drive for you at hour 6 — do not add another. The rebuild finishes inside one hourly tick, so read its length from the log line \"Rebuild complete after 0.45 h (27 min)\" or from the rebuild row under Instruments, which keeps the last rebuild's figure. Then load the PowerStore ×2 preset in the Build panel and read the same line again, and set Nodes to 5 on the PowerScale preset for the third figure.",
        "novice": "The model starts with twenty servers and breaks a disk for you at hour 6, so do not break another. One step of this model is a whole hour and this repair takes less than that, so read its length from the event-log line \"Rebuild complete after 0.45 h (27 min)\", or from the rebuild row under Instruments. Then choose the PowerStore preset in the Build panel and read the same line again. Setting the number of servers to 5 gives the third figure the questions use."
       }
      }
     ],
     "note": {
      "standard": "Finally the same event priced on both architectures, with the rate written down: survivors × per-node contribution against one controller pair's fixed budget.",
      "novice": "Finally, the same broken disk on both kinds of system, with the speed of the repair written down."
     }
    }
   ],
   "predict": {
    "q": {
     "standard": "One of six PowerFlex nodes dies. How many nodes do the rebuild work: one, two, or all five survivors?",
     "novice": "A storage pool is spread over six servers and one of them breaks. How many of the remaining servers help rebuild the lost copies?"
    },
    "options": [
     {
      "standard": "One spare node",
      "novice": "One spare server"
     },
     {
      "standard": "Two partner nodes",
      "novice": "Two partner servers"
     },
     {
      "standard": "All five survivors",
      "novice": "All five remaining servers"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "All five survivors. At the rebuild step the number of rebuild participants equals the number of nodes online. A controller array can spread a rebuild over many drives, but all of it runs through one controller pair whose budget is fixed however large the array grows — which is why a bigger pool here rebuilds faster and a bigger array does not.",
     "novice": "All five. Every server that is left helps, at the same time, so the bigger the pool the faster the repair. An ordinary array has one pair of controllers doing that work however big it gets."
    },
    "cite": [
     "DellPowerFlex/backend/tests/test_engine.py::test_every_surviving_node_rebuilds"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Does PowerFlex I/O stop during the failure?",
      "novice": "When one of the six servers dies, do the clients stop being served?"
     },
     "a": {
      "standard": "It dips; it does not pause. Client I/O reads 1,800k with six nodes, 1,500k the moment node 6 dies (five nodes at roughly 300k each), 1,380k during the rebuild while repair traffic takes its share, and 1,500k once protection is restored — five nodes' worth, not six. There is no failover gap, but the twin is careful about what its steps are too coarse to draw: requests already in flight to the dead node wait out a timeout of a few seconds before they are retried against the other copy.",
      "novice": "The speed drops; the clients are never left waiting for a changeover. The client number reads 1,800k with six servers, 1,500k as soon as one dies (five servers at about 300 thousand each), 1,380k while the repair runs, and 1,500k afterwards — five servers' worth. Requests that were already on their way to the dead server do wait a few seconds before they are sent to the other copy."
     },
     "cite": [
      "DellPowerFlex/backend/tests/test_engine.py::test_service_survives_the_failure"
     ]
    },
    {
     "q": {
      "standard": "PowerScale grows from 4 to 6 nodes at addnode. What happens to migrations required and to used percent?",
      "novice": "The system grows from 4 servers to 6. What happens to the amount of data an administrator has to move, and to how full the system is?"
     },
     "a": {
      "standard": "Migrations required counts the administrator-planned moves of data across a volume boundary that growth would force; there are no volume boundaries here, so it stays at 0. Capacity goes from 400 to 600 TB and used falls from 81% to 54% — nothing was deleted, and the rebalance that follows spreads data onto the new nodes as a background task, not as a project.",
      "novice": "The amount an administrator has to move stays at zero: there are no fixed containers to move data between. Space goes from 400 to 600 TB and the system goes from 81% full to 54% full, without anything being deleted. The system does shuffle data onto the new servers afterwards, but it does that by itself, in the background, while still serving."
     },
     "cite": [
      "DellPowerScale/backend/tests/test_engine.py::test_growing_the_cluster_requires_no_migration",
      "DellPowerScale/backend/tests/test_engine.py::test_capacity_grows_with_nodes_not_with_planning"
     ]
    },
    {
     "q": {
      "standard": "In which Exascale phases is the metadata server active?",
      "novice": "At which moments is the server that keeps track of where the pieces are actually working?"
     },
     "a": {
      "standard": "Exactly mount and layout — it is absent from every phase that moves bulk data. Throughput peaks at 48,000 Gb/s (about 6 TB/s) with all four drawn data servers streaming; the map's four stand in for roughly forty 1U units in a real rack, so the fan-out requirement is a property of the drawing and 6 TB/s is the rack's figure.",
      "novice": "Only twice: when the connection is made, and when the map of the pieces is handed over. It does no work at all while data is moving. The speed peaks at 48,000 gigabits a second, which is about 6 terabytes a second, with all four storage servers feeding at once — and those four stand for about forty in a real rack."
     },
     "cite": [
      "DellExascale/backend/tests/test_engine.py::test_metadata_leaves_the_data_path",
      "DellExascale/backend/tests/test_engine.py::test_peak_throughput_reaches_rack_scale"
     ]
    },
    {
     "q": {
      "standard": "In the physics app, does a 20-node cluster rebuild faster than a 5-node cluster, and faster than a dual-controller array?",
      "novice": "In the last model, is the repair quicker with twenty servers than with five, and quicker than on an array with two controllers?"
     },
     "a": {
      "standard": "Faster than both: about 0.45 h (27 min) on 20 nodes, 2.1 h on 5, and 3.6 h on the PowerStore ×2 preset, whose rate is one controller pair's fixed budget at any size. The rate is the per-node contribution times the peers that hold the lost data, so it rises with every node added. Rates are illustrative.",
      "novice": "Quicker than both: about 27 minutes with twenty servers, 2.1 hours with five, and 3.6 hours on the two-controller array, which repairs at the same speed however big it is. Every server added puts another helper on the job. The numbers are made up to show the shape, not measured."
     },
     "cite": [
      "PhysicsStorage/backend/tests/test_engine.py::test_rebuild_faster_with_more_nodes_and_the_inversion"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellPowerFlex",
     "step": 4,
     "field": "iops_thousands",
     "value": 1800
    },
    {
     "twin": "DellPowerFlex",
     "step": 5,
     "field": "iops_thousands",
     "value": 1500
    },
    {
     "twin": "DellPowerFlex",
     "step": 6,
     "field": "rebuild_participants",
     "value": 5
    },
    {
     "twin": "DellPowerFlex",
     "step": 6,
     "field": "nodes_online",
     "value": 5
    },
    {
     "twin": "DellPowerFlex",
     "step": 6,
     "field": "iops_thousands",
     "value": 1380
    },
    {
     "twin": "DellPowerFlex",
     "step": 7,
     "field": "iops_thousands",
     "value": 1500
    },
    {
     "twin": "DellPowerScale",
     "step": 4,
     "field": "used_percent",
     "value": 81
    },
    {
     "twin": "DellPowerScale",
     "step": 5,
     "field": "used_percent",
     "value": 54
    },
    {
     "twin": "DellPowerScale",
     "step": 5,
     "field": "capacity_tb",
     "value": 600
    },
    {
     "twin": "DellPowerScale",
     "step": 5,
     "field": "migrations_required",
     "value": 0
    },
    {
     "twin": "DellExascale",
     "agg": "max",
     "field": "throughput_gbps",
     "value": 48000
    }
   ],
   "scenarioPins": [
    {
     "twin": "PhysicsStorage",
     "scenario": "scale-out-rebuild",
     "step": -1,
     "field": "lastRebuildH",
     "value": 0.45,
     "tol": 0.05
    },
    {
     "twin": "PhysicsStorage",
     "scenario": "scale-out-rebuild",
     "step": -1,
     "field": "lastRebuildH",
     "value": 2.1,
     "tol": 0.1,
     "patch": {
      "config": {
       "units": 5
      }
     }
    },
    {
     "twin": "PhysicsStorage",
     "scenario": "scale-out-rebuild",
     "step": -1,
     "field": "lastRebuildH",
     "value": 3.6,
     "tol": 0.1,
     "patch": {
      "config": {
       "product": "powerstore",
       "units": 2,
       "drivesPerUnit": 12,
       "protection": "raid6"
      }
     }
    }
   ],
   "lab": {
    "twin": "PhysicsStorage",
    "port": 5206,
    "id": "size-for-the-survivor",
    "title": "Size for the survivor's worst hour",
    "difficulty": 1,
    "label": "Open the lab: Size for the survivor's worst hour",
    "goal": {
     "standard": "A controller dies mid-run and a write burst lands after it. Deliver the IOPS through all of it without utilization ever passing the knee — the queueing knee from this module, met on the day half the front end is gone.",
     "novice": "Half way through the run one controller fails, and later a burst of saving arrives. The array has to keep serving the whole time, and never get so busy that waiting times run away. Size it for that hour, not for a quiet one."
    },
    "lever": {
     "standard": "Size against the survivor's share, not the pair's: the knee is a utilization, so the headroom you need is set by the worst moment, not the average.",
     "novice": "Plan for one controller doing all the work, not two sharing it. Waiting time explodes near full, so leave room for the worst moment."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsStorage/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsStorage/backend/tests/test_labs.py::test_there_are_four_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Exascale's fan-out reads converge on one reader at once: the incast the SN6000's congestion control has to absorb. The next module is that network.",
     "novice": "When many storage servers answer one reader at the same moment, the network gets a traffic jam. Next: networks that never drop data, even in a jam."
    },
    "next": "M8"
   }
  },
  {
   "id": "M8",
   "title": "The fabric: lossless two ways",
   "core": true,
   "idea": {
    "standard": "Ethernet (the SN6000 twin) proves losslessness under stress; InfiniBand (the Quantum-X800 twin) makes loss impossible to express.",
    "novice": "One of these two networks, the ordinary kind called Ethernet, reacts fast to traffic jams so nothing gets lost. The other, called InfiniBand, never sends anything until the receiver says it has room, so nothing can get lost."
   },
   "prereqs": [
    "M4",
    "M7"
   ],
   "background": {
    "standard": "NVLink stops at the chassis or rack wall, so traffic between servers is the fabric's job. Incast is the hard case: many senders converging on one receiver at once, with only a switch buffer to absorb it.",
    "novice": "Inside one server, and inside one of those big racks, short private links join the chips. Past that wall the traffic crosses ordinary network cables, and that network is what this module is about. The hard case is called incast: many machines sending to the same machine at the same moment, with only a small waiting space inside the switch to hold what does not fit."
   },
   "objectives": [
    {
     "standard": "Contrast the two ways a fabric avoids loss: Ethernet reacting in time (ECN marking, PFC pauses, adaptive routing) against InfiniBand refusing to transmit without granted buffer credits.",
     "novice": "Say how each of the two networks avoids throwing data away: one notices a cable filling up and reacts in time, the other never sends anything until the receiver has promised it room."
    },
    {
     "standard": "Read the two counters on the Quantum-X800's SHARP step and say what each one measures.",
     "novice": "Read the two meters on the step where the switches start doing the arithmetic themselves, and say what each one counts."
    },
    {
     "standard": "Recognize a gray failure: what the dashboard reports, and what the job experiences.",
     "novice": "Spot a fault the network's own status lights never show, and say how you would notice it anyway."
    }
   ],
   "entries": [
    {
     "twin": "DellPowerSwitchSN6000",
     "port": 5185,
     "pageTitle": "PowerSwitch SN6000 Inside",
     "trace": "fabric",
     "name": "PowerSwitch SN6000 Ethernet fabric",
     "note": {
      "standard": "This is the reacting half of the title: Ethernet, which drops by default, kept lossless by marking, pausing and rerouting in time.",
      "novice": "This is the network that reacts. It is Ethernet, the ordinary kind of network, taught not to throw anything away."
     },
     "links": [
      {
       "kind": "tour",
       "id": "zero-drops-under-stress",
       "label": "Guided tour, at zero drops under stress",
       "how": {
        "standard": "The counters beside the map are the point. Read four rows in order: dropped packets, busiest link, ECN-marked (busiest link), PFC pauses. The ECN row is a percentage of the packets on that one saturated link, not of the fabric's traffic.",
        "novice": "The rows of numbers beside the picture are the point. Read them in order: dropped packets, busiest link, then marked so senders slow down (ECN), then pauses, one traffic class (PFC). Those last two are how this network reacts: a mark tells a sender to ease off, and a pause stops one kind of traffic for an instant. The marked row counts packets on the one busiest cable, not in the whole network."
       }
      },
      {
       "kind": "phase",
       "value": "congestion",
       "label": "Fabric trace, at congestion",
       "how": {
        "standard": "The link opens paused on the congestion step. Read dropped packets and the busiest link, then press Step once for the reroute and read both again, plus fabric throughput.",
        "novice": "The link opens stopped on the step where the network is busiest. Read the dropped packets row and the busiest cable row. Then press Step once, to the next step, and read them again along with the total traffic."
       }
      }
     ]
    },
    {
     "twin": "DellQuantumX800",
     "port": 5202,
     "pageTitle": "Quantum-X800 InfiniBand Inside",
     "trace": "fabric",
     "name": "Quantum-X800 InfiniBand fabric",
     "note": {
      "standard": "The other half of the title: InfiniBand, where a sender may not transmit until the receiver has granted it buffer credits, so loss is not expressible at the link layer. Same two-tier topology, opposite premise.",
      "novice": "Now the other network. Here a sender is not allowed to send anything until the receiver has promised it a place to put it. That promise is called a credit. Nothing can be lost, because nothing is sent without somewhere to land."
     },
     "links": [
      {
       "kind": "tour",
       "id": "credits-before-bytes",
       "label": "Guided tour, at credits before bytes",
       "how": {
        "standard": "Read the sent-without-credit counter. It is zero here for a different reason than the SN6000's dropped-packets zero: not held down by control loops, but unreachable by construction.",
        "novice": "Read the row called sent without credit. It is zero, like the dropped packets row on the other network, but for a different reason: there, the network works hard to keep it at zero; here, there is no way for it to be anything else."
       }
      },
      {
       "kind": "tour",
       "id": "sharp-counters-cross",
       "label": "Guided tour, as the SHARP counters cross",
       "how": {
        "standard": "Two counters move in opposite directions: fabric traffic and effective all-reduce. Note the busiest link on the step before (64%) — the fabric was not congested, so the rate does not rise because congestion eased.",
        "novice": "Watch two meters move opposite ways: the traffic crossing the network goes down, and the speed of useful work goes up. Look at the busiest cable on the step before this one: it is only about two thirds full, so the network was not jammed. Something other than relief is making the work faster."
       }
      },
      {
       "kind": "phase",
       "value": "burst",
       "label": "Fabric trace, at the incast burst",
       "how": {
        "standard": "Many senders converge on one receiver. Read sent without credit, then sender stall: this is where the credit scheme sends its bill.",
        "novice": "Here many machines send to one machine at once. Read the sent without credit row, then the sender stall row: waiting is what this design costs instead of losing data."
       }
      }
     ]
    },
    {
     "twin": "PhysicsFabric",
     "port": 5207,
     "pageTitle": "Network Fabrics &middot; Flow &amp; Congestion Simulator",
     "name": "Fabric physics",
     "note": {
      "standard": "A live simulator rather than a trace: it models this module's two fabrics and a third switch it does not use, the E3200 campus switch from the electives.",
      "novice": "This one is a live simulator, not a recorded sequence. It can model both networks from this module, and a third, smaller office switch that this module does not use."
     },
     "links": [
      {
       "kind": "scenario",
       "id": "gray-failure",
       "title": "Gray failure",
       "label": "Gray failure",
       "how": {
        "standard": "The app opens as a console. Press Run and watch three readings in Instruments: the status line (ALL GREEN, says the fabric), FCT (64 MB), and affected flows (useful traffic). One link starts losing 0.1% of its packets silently at t=180 s, and at t=400 s its margin slips a little further. Compare the fabric-wide number with the affected-flow one before you decide how bad this is.",
        "novice": "This page opens as a wall of instruments; ignore most of it. Press Run and watch three readings in the Instruments panel: the status line that says ALL GREEN, the line called FCT (how long one transfer takes), and the line called affected flows. Part-way through the run, one cable quietly starts losing one packet in a thousand, and a few minutes later it gets a little worse. Notice that the whole-network figure and the figure for the traffic actually crossing that cable are very different numbers."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "The SN6000's hottest link reaches 98%. How many packets does the fabric drop?",
     "novice": "The busiest cable in the network is 98% full. How many pieces of data get thrown away?"
    },
    "options": [
     "None",
     "A few, then it recovers",
     "About 2% of traffic"
    ],
    "answer": 0,
    "reveal": {
     "standard": "None, on every step. Adaptive routing then cools the hot link to 71% while total fabric throughput rises from 24 to 31 Tb/s.",
     "novice": "None at all. Then the network moves some traffic onto quieter paths, so the busy cable calms down and total traffic actually goes up."
    },
    "cite": [
     "DellPowerSwitchSN6000/backend/tests/test_engine.py::test_fabric_never_drops_a_packet",
     "DellPowerSwitchSN6000/backend/tests/test_engine.py::test_congestion_actually_happens_and_is_survived",
     "DellPowerSwitchSN6000/backend/tests/test_engine.py::test_adaptive_routing_relieves_without_losing_work"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "When SHARP turns on in the Quantum-X800 twin, what happens to fabric traffic and to the effective all-reduce rate, and why does the rate rise?",
      "novice": "On the step where the switches start adding up the numbers themselves, what happens to the two meters — the traffic crossing the network, and the speed of useful work — and why does the second one go up?"
     },
     "a": {
      "standard": "Fabric traffic falls from 36 to 22 Tb/s while the effective all-reduce rate rises from 1,600 to 2,900 Gb/s. The rate does not rise because congestion eased: the busiest link was 64% on the step before, so nothing was congested. It rises because the reduction stopped being a ring of steps between GPUs and became a tree inside the switches — each contribution crosses the fabric once and is added on the way, and a sum is smaller than the numbers that made it.",
      "novice": "The traffic crossing the network falls, from 36 to 22 (in trillions of bits a second), while the speed of useful work rises, from 1,600 to 2,900 (in billions of bits a second). It is not that the traffic jam cleared: the busiest cable was only about two thirds full before. It speeds up because the adding up now happens inside the switches as the numbers go past, so each machine's numbers cross the network once instead of being passed all the way around the group — and a total is smaller than the numbers that made it."
     },
     "cite": [
      "DellQuantumX800/backend/tests/test_engine.py::test_sharp_moves_the_math_into_the_fabric"
     ]
    },
    {
     "q": {
      "standard": "What does the incast burst cost InfiniBand, if not drops?",
      "novice": "When many machines send to one machine at once, this network loses nothing. So what does it cost instead?"
     },
     "a": {
      "standard": "Stalls: 1,800 µs per second of waiting, on the burst step only, with the busiest link at 97%. Packets sent without a credit stay at 0 everywhere. The bill arrives as waiting, not as lost work.",
      "novice": "Waiting. On that step the senders spend about 1,800 microseconds of every second held up, and the busiest cable is 97% full. The row counting data sent without permission stays at zero, as it does on every step. Nothing is lost; people wait instead."
     },
     "cite": [
      "DellQuantumX800/backend/tests/test_engine.py::test_the_burst_stalls_senders_instead_of_losing_work",
      "DellQuantumX800/backend/tests/test_engine.py::test_no_packet_is_ever_sent_without_a_credit"
     ]
    },
    {
     "q": {
      "standard": "In the physics app, what does the status panel show after a gray failure, and which of its throughput numbers describes what the job feels?",
      "novice": "In the live simulator, what do the status lights say after one cable quietly starts losing data — and which of the two traffic numbers tells you how bad it is for the work being done?"
     },
     "a": {
      "standard": "All green, with the switch-reported drops at zero, for the whole run. At t=180 s the sick link's margin falls to -1.11 dB and one 64 MB transfer stretches from 0.68 ms to 0.78 ms; at t=400 s the margin slips to -1.25 dB and the same transfer takes 1.21 ms. Two throughput numbers disagree: fabric-wide delivery is down 1.4% and then 5.1%, because the sick link is one leaf's share of eight, while goodput on the flows actually crossing it is down 11.4% and then 40.8%. The fabric-wide average is the misleading one here. A collective finishes when its slowest rank does, so the affected-flow figure is the one the job feels.",
      "novice": "Every light stays green and the network still reports zero packets thrown away for the whole run. When the cable first goes bad, one transfer takes a little longer (0.68 to 0.78 milliseconds). When it slips a little further, the same transfer takes 1.21 milliseconds, nearly twice the healthy time. There are two traffic figures and they disagree. Across the whole network, only 1.4% and then 5.1% of the traffic is missing, because the bad cable carries one eighth of it. For the traffic that actually crosses that cable, 11.4% and then 40.8% is gone. The second number is the one that matters: the team of processors only moves on when its slowest member has finished."
     },
     "cite": [
      "PhysicsFabric/backend/tests/test_engine.py::test_gray_failure_green_and_wrong"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellPowerSwitchSN6000",
     "step": 6,
     "field": "peak_link_percent",
     "value": 98
    },
    {
     "twin": "DellPowerSwitchSN6000",
     "step": 7,
     "field": "peak_link_percent",
     "value": 71
    },
    {
     "twin": "DellPowerSwitchSN6000",
     "step": 6,
     "field": "fabric_tbps",
     "value": 24
    },
    {
     "twin": "DellPowerSwitchSN6000",
     "step": 7,
     "field": "fabric_tbps",
     "value": 31
    },
    {
     "twin": "DellPowerSwitchSN6000",
     "agg": "max",
     "field": "dropped_packets",
     "value": 0
    },
    {
     "twin": "DellQuantumX800",
     "step": 6,
     "field": "fabric_tbps",
     "value": 36
    },
    {
     "twin": "DellQuantumX800",
     "step": 7,
     "field": "fabric_tbps",
     "value": 22
    },
    {
     "twin": "DellQuantumX800",
     "step": 6,
     "field": "allreduce_gbps",
     "value": 1600
    },
    {
     "twin": "DellQuantumX800",
     "step": 6,
     "field": "peak_link_percent",
     "value": 64
    },
    {
     "twin": "DellQuantumX800",
     "step": 7,
     "field": "allreduce_gbps",
     "value": 2900
    },
    {
     "twin": "DellQuantumX800",
     "step": 8,
     "field": "stall_micros_per_sec",
     "value": 1800
    },
    {
     "twin": "DellQuantumX800",
     "step": 8,
     "field": "peak_link_percent",
     "value": 97
    }
   ],
   "scenarioPins": [
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": 100,
     "field": "fctMs",
     "value": 0.68,
     "tol": 0.01
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": 300,
     "field": "fctMs",
     "value": 0.78,
     "tol": 0.01
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": 300,
     "field": "affectedFlowPenaltyPct",
     "value": 11.4
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": 300,
     "field": "goodputPenaltyPct",
     "value": 1.4
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": -1,
     "field": "fctMs",
     "value": 1.21,
     "tol": 0.01
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": -1,
     "field": "statusAllGreen",
     "value": true
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": -1,
     "field": "droppedPps",
     "value": 0
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": -1,
     "field": "affectedFlowPenaltyPct",
     "value": 40.8
    },
    {
     "twin": "PhysicsFabric",
     "scenario": "gray-failure",
     "step": -1,
     "field": "goodputPenaltyPct",
     "value": 5.1
    }
   ],
   "lab": {
    "twin": "PhysicsFabric",
    "port": 5207,
    "id": "elephants-on-a-budget",
    "title": "Tame the elephants on a power budget",
    "difficulty": 1,
    "label": "Open the lab: Tame the elephants on a power budget",
    "goal": {
     "standard": "Carry a wall of elephant flows with the worst link off its ceiling, inside a fabric power budget — then push the worst link lower still. ECMP hashes flows, not bytes, so the losslessness this module watched is not the same thing as a balanced fabric.",
     "novice": "A few very large transfers have to cross the network, and the busiest link must not run close to full. You also have a limit on how much electricity the switches and optics may use. Spreading traffic is done by a hash of each flow, so a handful of big flows can land on the same link no matter how much capacity exists."
    },
    "lever": {
     "standard": "More spines buy balance and cost optics power; adaptive routing buys it without the ports. Read both against the budget.",
     "novice": "You can add more switches (which costs power) or turn on routing that moves traffic off a busy link (which does not)."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsFabric/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsFabric/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "A gray failure is damage the dashboard does not show. Ransomware has the same shape, so the next module starts from the question the gray link raises: what can you still trust?",
     "novice": "Some problems don't show up on the dashboard at all. Ransomware is like that. Next: how to keep a safe copy, prove it is clean, and keep attackers away from it."
    },
    "next": "M9",
    "also": [
     {
      "module": "N7",
      "text": {
       "standard": "The adapters at the ends of these links are computers themselves; the NVIDIA track opens a ConnectX-8 and a BlueField-3.",
       "novice": "The network cards at each end of these cables are small computers themselves. The NVIDIA track looks inside two of them."
      }
     }
    ]
   },
   "failures": [
    {
     "twin": "DellPowerSwitchSN6000",
     "port": 5185,
     "trace": "fabric",
     "name": "SN6000: the gray link that reads green",
     "scenario": "gray-link",
     "at": {
      "kind": "phase",
      "value": "blind"
     },
     "label": "Gray-link trace, paused while every link still reports up",
     "q": {
      "standard": "One leaf-to-spine optic starts corrupting frames and the all-reduce stretches from 120 ms to 205 ms. What does the link-state panel show during the slowdown, what does the dropped-packets counter read, and at which step does job throughput come back: when telemetry names the bad link, or later?",
      "novice": "One cable end in the network starts garbling data and the training job slows down by more than half. What do the network's status lights show? How many packets does the network say it dropped? And does the job speed up again as soon as someone finds the bad link?"
     },
     "options": [
      "One link down, drops climbing, recovery when telemetry finds it",
      "All links up, zero drops, recovery when telemetry finds it",
      "All links up, zero drops, recovery only when an operator steers traffic off the link"
     ],
     "answer": 2,
     "a": {
      "standard": "All 8 uplinks read up the whole time: the link errs below the threshold at which its own physical layer would take it down. droppedPackets stays 0, because no buffer overflowed; the loss is corruption, counted as NIC retransmits. Naming the link fixes nothing: throughput on the telemetry step equals the blind steps, 17 Tb/s. It recovers only at the steer step, when an operator withdraws routing from the link so it leaves the equal-cost group while still up (26 Tb/s, 134 ms, the surviving leaf-2 uplink at 92%), and returns to the healthy 29 Tb/s only after the port is shut, the optic replaced and the link retrained. Adaptive routing does not help unprompted: it picks paths by queue occupancy and utilization, and a corrupting link is not congested. NVIDIA's published account of this fault disables the port directly; withdrawing routing first is operator practice. Figures are illustrative.",
      "novice": "Every link shows as working, and the dropped-packet count stays at zero. Nothing overflowed; the data is being damaged in flight and quietly sent again, which is what makes the job slow. Finding the bad link does not fix anything by itself. The job speeds up only when a person tells the network to stop using that link, and gets back to full speed only after the faulty part is replaced. The network's automatic path-picking does not help, because it avoids busy links, and a link that garbles data is not busy. The numbers are illustrative."
     },
     "cite": [
      "DellPowerSwitchSN6000/backend/tests/test_gray_link.py::test_throughput_recovers_only_after_traffic_is_steered",
      "DellPowerSwitchSN6000/backend/tests/test_gray_link.py::test_the_sick_link_reports_up_through_the_blind_steps",
      "DellPowerSwitchSN6000/backend/tests/test_gray_link.py::test_finding_the_link_fixes_nothing",
      "DellPowerSwitchSN6000/backend/tests/test_gray_link.py::test_congestion_loss_is_still_zero",
      "DellPowerSwitchSN6000/backend/tests/test_gray_link.py::test_moving_traffic_is_an_operator_action_not_adaptive_routing"
     ],
     "pins": [
      {
       "step": 0,
       "field": "collectiveMs",
       "value": 120
      },
      {
       "step": 2,
       "field": "collectiveMs",
       "value": 205
      },
      {
       "step": 2,
       "field": "sickLinkStatus",
       "value": "up"
      },
      {
       "step": 4,
       "field": "fabricTbps",
       "value": 17
      },
      {
       "step": 5,
       "field": "fabricTbps",
       "value": 26
      },
      {
       "step": 5,
       "field": "collectiveMs",
       "value": 134
      },
      {
       "step": 5,
       "field": "peakLinkPercent",
       "value": 92
      },
      {
       "step": 8,
       "field": "fabricTbps",
       "value": 29
      },
      {
       "agg": "max",
       "field": "droppedPackets",
       "value": 0
      }
     ]
    }
   ]
  },
  {
   "id": "M9",
   "title": "Survive, verify, contain",
   "core": true,
   "idea": {
    "standard": "Three separate questions: does a copy survive, is it clean, and who can reach it.",
    "novice": "Protecting data is three different jobs that people often mix up: keeping a copy that attackers can't touch, checking that copy isn't already damaged, and controlling who can get in at all."
   },
   "prereqs": [
    "M6"
   ],
   "background": {
    "standard": "Snapshots and deduplication.",
    "novice": "A snapshot is a saved picture of the data exactly as it was at one moment. Deduplication means storing each repeated piece of data once, so many backups take far less room than their sizes added up."
   },
   "objectives": [
    {
     "standard": "Tell apart isolation (does a copy survive), integrity (is the copy clean) and access (who can reach the data).",
     "novice": "Keep three jobs apart, because they are usually run together and solve different problems: keeping a copy an attacker cannot reach, checking that copy is not already damaged, and controlling who can get to the data at all."
    },
    {
     "standard": "Explain why recovery time is set by the decision plus the bandwidth.",
     "novice": "Explain why getting the systems back takes as long as it does: the hours people spend deciding which copy to use and checking it, plus the hours the data spends travelling down the wire."
    }
   ],
   "entries": [
    {
     "twin": "DellPowerProtect",
     "port": 5183,
     "trace": "lifecycle",
     "name": "PowerProtect and the cyber vault",
     "links": [
      {
       "kind": "tour",
       "id": "airgap-discipline",
       "label": "Guided tour, at air-gap discipline"
      },
      {
       "kind": "phase",
       "value": "attack",
       "label": "Lifecycle trace, at the attack",
       "how": {
        "standard": "Watch the air gap row in Telemetry and the right-hand half of the map. At the attack the gap reads closed and every vault block is dark, and the attack never had a route to try.",
        "novice": "Look at the row called air gap and at the right-hand side of the picture. During the attack the gap says closed and everything on the vault side stays dark. Nothing stopped the attack there; there was simply no way through."
       }
      }
     ],
     "pageTitle": "PowerProtect Inside",
     "note": {
      "standard": "First question: does a copy survive at all. The vault's power is that nothing in production can reach it, not that its hardware is better.",
      "novice": "First question: is there still a good copy anywhere. What protects the locked-away copy is that nothing in the attacked network can get to it."
     }
    },
    {
     "twin": "DellCyberDetect",
     "port": 5192,
     "trace": "detect",
     "name": "Cyber Detect",
     "links": [
      {
       "kind": "tour",
       "id": "blind-then-read",
       "label": "Guided tour, blind then reading",
       "lockedLabel": "Guided tour, the detection story"
      },
      {
       "kind": "phase",
       "value": "blind",
       "label": "Detection trace, while metadata is blind",
       "lockedLabel": "Detection trace, part-way through the attack",
       "how": {
        "standard": "Read the snapshots corrupted row against the metadata alerts row, then look at the timeline: every snapshot is drawn identically, because at that moment they genuinely cannot be told apart.",
        "novice": "Read the row counting damaged copies against the row counting alarms. Then look at the row of copies: they all look the same, because at that moment they really are impossible to tell apart. That is where the administrator is standing."
       }
      },
      {
       "kind": "phase",
       "value": "verdict",
       "label": "Detection trace, at the verdict",
       "how": {
        "standard": "The deliverable is a date, not an alert: the last clean copy row names snapshot 3, and content confidence has moved from a dash to 99%.",
        "novice": "What the analysis hands back is a date, not an alarm: the last good copy row now names a copy, and the confidence row has gone from a dash to 99%."
       }
      }
     ],
     "pageTitle": "Dell Cyber Detect Inside",
     "note": {
      "standard": "Second question, and a different one: the copy survived, but is it already corrupted. Cyber Detect reads the bytes inside each snapshot instead of the descriptions around them.",
      "novice": "Second question, and it is not the same one: the copy survived, but was it already damaged before it was saved? This model opens the copies and reads what is inside them, instead of looking at their names and dates."
     }
    },
    {
     "twin": "DellFortZero",
     "port": 5195,
     "trace": "access",
     "name": "Fort Zero zero trust",
     "links": [
      {
       "kind": "tour",
       "id": "breach-reaches-nothing",
       "label": "Guided tour, where the breach reaches nothing"
      },
      {
       "kind": "phase",
       "value": "grant",
       "label": "Access trace, at an approved request and its lease",
       "how": {
        "standard": "An approved request reaches one resource, and the grant remaining row starts at 300s. Access is a lease with an end, not a property someone now has.",
        "novice": "A request that was approved reaches exactly one thing, and the row grant remaining starts at 300s, five minutes, counting down. Permission here has an end built into it."
       }
      },
      {
       "kind": "phase",
       "value": "breach",
       "label": "Access trace, at the breach",
       "how": {
        "standard": "The attacker is genuinely inside the network here. Read resources reachable and implicit trust grants: both 0, and grant remaining is a dash, because outside a grant there is no lease at all.",
        "novice": "Here the attacker really is inside the office network. Read the two rows: things it can reach, 0, and access given just for being inside, 0. The grant remaining row is a dash, because there is no permission running."
       }
      }
     ],
     "pageTitle": "Dell Project Fort Zero Inside",
     "note": {
      "standard": "Third question, separate again: who can reach the data at all. Isolation and integrity both assume an attacker already inside; this is what being inside buys.",
      "novice": "Third question, and again a different one: who can get to the data in the first place. The two models above both assume an attacker is already inside the network. This one asks what being inside is actually worth."
     }
    },
    {
     "twin": "PhysicsResilience",
     "port": 5209,
     "name": "Resilience physics",
     "links": [
      {
       "kind": "scenario",
       "id": "backups-arent-enough",
       "title": "Backups aren't enough",
       "label": "Backups aren't enough",
       "how": {
        "standard": "Corruption starts at hour 240 and takes the backup repository with it, because production can reach it. Watch copies intact, repo then vault: 9 and 9 before, 0 and 9 when the restore is ordered at hour 290. Copies accrue one a day, so ten exist by hour 240. All ten are in the vault and nine are clean: the tenth was taken in the hour the corruption started, and the sync copied it in without inspecting it. Then press Repository only under Architecture and play it again: the log at hour 290 reads no backup exists intact.",
        "novice": "At hour 240 the damage starts and the ordinary backup store goes with it, because the attacked systems can reach it. Watch the row counting copies still good on each side of the gap: nine and nine before, then 0 for the repository and 9 for the vault when the restore is ordered at hour 290. Copies build up one a day, so ten exist by hour 240. All ten went into the vault but only nine are good: the vault takes a copy without checking it, and the tenth was already damaged. Then press Repository only on the left and play it again: with no vault, the log says no backup exists intact."
       }
      },
      {
       "kind": "scenario",
       "id": "rto-surprise",
       "title": "The RTO surprise",
       "label": "The RTO surprise",
       "how": {
        "standard": "Instruments shows the two terms of the recovery time separately: about 6 h deciding and validating, and about 55.6 h moving 200 TB at 1 GB/s, so about 62 h from the restore order. Then drag Restore pipe to 4 GB/s and rerun: the transfer term divides, the decision term does not.",
        "novice": "The screen splits the recovery time into its two parts: about 6 hours deciding and checking, and about 56 hours moving 200 TB down a 1 GB per second pipe, about 62 hours in all. Then drag the slider called Restore pipe to 4 GB/s and play it again: the moving part shrinks, the deciding part does not."
       }
      }
     ],
     "pageTitle": "Security &amp; Resilience &middot; Timeline Simulator",
     "note": {
      "standard": "Now the three questions together on one clock, with the hours priced. This app opens as a dense console and starts playing on its own: the button reads Pause because the run is already going.",
      "novice": "Now all three questions at once, on one clock, with the hours counted. This page is busy, and it starts playing by itself: the button says Pause because the run is already under way, not because it is stuck."
     }
    }
   ],
   "predict": {
    "q": {
     "standard": "Ransomware encrypts snapshots over several days. How many alerts does metadata-based detection raise before byte-level inspection runs?",
     "novice": "Ransomware quietly scrambles saved copies over several days. A monitor watches file names, how many files change at once, and how busy the disks are. How many alarms does it raise?"
    },
    "options": [
     "Zero",
     "One, on the first encrypted snapshot",
     "One per encrypted snapshot"
    ],
    "answer": 0,
    "reveal": {
     "standard": "Zero. At the blind step 4 of 7 snapshots are corrupted and metadata alerts are still 0. Content confidence reads nothing at all, a dash, because nothing has read the bytes yet; once inspection runs it reads 99%, and the verdict names snapshot 3 as the last clean copy.",
     "novice": "None. Four of seven copies are already damaged and the monitor is silent. The confidence row is a dash, not a zero, because nothing has looked inside the copies yet. Only reading the actual bytes finds the damage, and what comes back is not an alarm but a date: the last good copy."
    },
    "cite": [
     "DellCyberDetect/backend/tests/test_engine.py::test_metadata_detection_is_blind_while_corruption_spreads",
     "DellCyberDetect/backend/tests/test_engine.py::test_confidence_comes_only_from_reading_content",
     "DellCyberDetect/backend/tests/test_engine.py::test_the_named_copy_is_actually_clean"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "In PowerProtect, in which phases is the air gap open?",
      "novice": "In the PowerProtect model, at which moments is the gap between production and the vault open?"
     },
     "a": {
      "standard": "Only replicate and recover. During the attack no vault region and no gap region is active, and the Telemetry row reads air gap: closed.",
      "novice": "Twice, and only twice: when a copy is taken into the vault, and when clean data is sent back out. Both times the vault opens it. During the attack the gap is shut, the whole right-hand half of the map stays dark, and the air gap row reads closed."
     },
     "cite": [
      "DellPowerProtect/backend/tests/test_engine.py::test_air_gap_discipline",
      "DellPowerProtect/backend/tests/test_engine.py::test_attack_cannot_reach_the_vault"
     ]
    },
    {
     "q": {
      "standard": "What dedupe ratio does PowerProtect's trace reach?",
      "novice": "The model says the estate has protected 500 TB, while only 25 TB is really stored. What does that mean, and what is it as a ratio?"
     },
     "a": {
      "standard": "20:1: 500 TB logical stored in 25 TB. The test requires at least 10:1.",
      "novice": "Twenty to one. Repeated pieces of data are kept once, so backups the estate counts as 500 TB take 25 TB of real flash. The model's own test only demands ten to one; this run reaches twenty."
     },
     "cite": [
      "DellPowerProtect/backend/tests/test_engine.py::test_dedupe_economics"
     ]
    },
    {
     "q": {
      "standard": "In Fort Zero the attacker holds an inside position at breach. How many resources can it reach?",
      "novice": "In the Fort Zero model an attacker is already inside the office network, the place a wall-based design calls safe. How many things can it get to?"
     },
     "a": {
      "standard": "None: at the breach step the screen reads resources reachable 0 while inside. Implicit trust grants are 0 on every step, and even a legitimate grant reaches at most one resource on a lease, which the grant step shows as grant remaining 300s.",
      "novice": "Nothing at all. Being inside is worth no access: the row called implicit trust grants reads 0 on every single step, the breach included, and resources reachable reads 0 while inside. Even a genuine, approved request reaches only one thing, and only for a while: open the grant step and the row grant remaining counts down from 300s, five minutes."
     },
     "cite": [
      "DellFortZero/backend/tests/test_engine.py::test_the_breach_reaches_nothing",
      "DellFortZero/backend/tests/test_engine.py::test_the_breach_is_actually_inside",
      "DellFortZero/backend/tests/test_engine.py::test_least_privilege_is_literal"
     ]
    },
    {
     "q": {
      "standard": "In the physics app, why does a 200 TB restore at 1 GB/s take days even with a clean copy?",
      "novice": "The right copy survived and it is undamaged. Why does getting the systems back still take days?"
     },
     "a": {
      "standard": "Recovery time is the decision time plus terabytes divided by bandwidth: 6 h deciding and validating, plus 200 TB at 1 GB/s, which is about 55.6 h, so about 62 h in all. Instruments shows the two terms as separate rows, and a faster pipe divides only the second. The test pins the total above 48 hours.",
      "novice": "Because two separate things take time and only one of them is the copying. About 6 hours go on choosing a copy and checking it is safe. Then 200 TB has to travel down a pipe that carries 1 GB every second, which is about 56 hours. Together, about 62 hours, more than two days. A wider pipe shortens the second part and leaves the first alone."
     },
     "cite": [
      "PhysicsResilience/backend/tests/test_engine.py::test_rto_is_decision_plus_bandwidth"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellCyberDetect",
     "step": 3,
     "field": "snapshots_corrupted",
     "value": 4
    },
    {
     "twin": "DellCyberDetect",
     "step": 3,
     "field": "metadata_alerts",
     "value": 0
    },
    {
     "twin": "DellCyberDetect",
     "step": 5,
     "field": "content_confidence_percent",
     "value": 99
    },
    {
     "twin": "DellCyberDetect",
     "step": 6,
     "field": "last_clean_snapshot",
     "value": 3
    },
    {
     "twin": "DellPowerProtect",
     "step": 2,
     "field": "logical_tb",
     "value": 500
    },
    {
     "twin": "DellPowerProtect",
     "step": 2,
     "field": "stored_tb",
     "value": 25
    },
    {
     "twin": "DellFortZero",
     "step": 5,
     "field": "trust_ttl_seconds",
     "value": 300
    },
    {
     "twin": "DellFortZero",
     "step": 8,
     "field": "resources_reachable",
     "value": 0
    }
   ],
   "lab": {
    "twin": "PhysicsResilience",
    "port": 5209,
    "id": "back-within-a-day",
    "title": "Back within a day, losing as little as you can",
    "difficulty": 1,
    "label": "Open the lab: Back within a day, losing as little as you can",
    "goal": {
     "standard": "An incident corrupts part of the estate before anyone contains it. Build the architecture that recovers anyway inside the recovery-time budget, then shrink the age of the newest intact copy. Only a vaulted copy survives — the air gap this module asserted is what makes the lab winnable at all.",
     "novice": "Something destroys part of the data before anyone stops it. Build a setup that gets the business running again within a day, and then make the surviving copy as recent as you can. Copies that the attack can reach do not count."
    },
    "lever": {
     "standard": "Restore time is decision time plus terabytes over the restore pipe; the RPO follows the vault's cadence, not the backup schedule.",
     "novice": "Getting back takes two things: how long people take to decide, and how fast the data can be copied back. How much you lose depends on how often the protected copy is refreshed."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsResilience/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsResilience/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Every one of these depended on someone watching. The next module is the watching, and the rest of the operations bill.",
     "novice": "All of this only works if someone is paying attention. Next: running and watching a whole estate of machines."
    },
    "next": "M10"
   },
   "failures": [
    {
     "twin": "DellPowerProtect",
     "port": 5183,
     "trace": "lifecycle",
     "name": "Data Domain: the clean that returns less than promised",
     "scenario": "cleaning-gc",
     "at": {
      "kind": "step",
      "value": 5,
      "expectPhase": "clean"
     },
     "label": "Cleaning trace, paused as the first clean lands",
     "q": {
      "standard": "The Data Domain is 96% full and reports 21 TB cleanable. Retention has already expired the old backups. When the weekly clean finishes, how much space comes back: 21 TB, more, or less, and why?",
      "novice": "A backup appliance is 96% full. Old backups have already been marked as expired, and the system says 21 TB can be cleaned up. When the weekly clean-up finishes, do you get 21 TB back, more, or less?"
     },
     "options": [
      "21 TB, the estimate is exact",
      "More, because expired locked data goes too",
      "Less, because something still references part of it"
     ],
     "answer": 2,
     "a": {
      "standard": "Less: 12 TB (illustrative). Expiry freed nothing by itself; stored terabytes fall only during a clean, and a clean frees only segments nothing references. The other 9 TB of the estimate belongs to deleted files still referenced by a lagging MTree replication snapshot (6 TB) and a forgotten snapshot (3 TB). Letting replication catch up and expiring the snapshot releases those 9 TB for a second clean, and the two cleans together return the 21 TB first estimated; Dell's KB says cleaning may need several runs. A further 3 TB the backup catalog calls expired was never in the estimate: it is under Retention Lock, the delete was refused, and it stays until its date.",
      "novice": "Less: 12 TB in this model. Marking a backup as expired does not free any space; only the clean-up does, and it can only remove data that nothing else still points to. The missing 9 TB is still pointed to by a copy job that has fallen behind (6 TB) and an old snapshot someone forgot (3 TB). Fix those two, run the clean-up again, and the rest comes back. Another 3 TB is locked against deletion until a set date, and no clean-up will touch it before then. The numbers are illustrative."
     },
     "cite": [
      "DellPowerProtect/backend/tests/test_cleaning_scenario.py::test_the_first_clean_returns_less_than_the_estimate",
      "DellPowerProtect/backend/tests/test_cleaning_scenario.py::test_expiry_alone_never_frees_space",
      "DellPowerProtect/backend/tests/test_cleaning_scenario.py::test_locked_files_are_never_counted_as_cleanable",
      "DellPowerProtect/backend/tests/test_cleaning_scenario.py::test_locked_data_is_never_reclaimed_before_its_lock_ends"
     ],
     "pins": [
      {
       "step": 3,
       "field": "storedTb",
       "value": 96
      },
      {
       "step": 3,
       "field": "cleanableTb",
       "value": 21
      },
      {
       "step": 5,
       "field": "reclaimedTb",
       "value": 12
      },
      {
       "step": 5,
       "field": "heldByReplicationTb",
       "value": 6
      },
      {
       "step": 5,
       "field": "heldBySnapshotTb",
       "value": 3
      },
      {
       "step": 5,
       "field": "heldByLockTb",
       "value": 3
      },
      {
       "step": 8,
       "field": "reclaimedTb",
       "value": 21
      }
     ]
    },
    {
     "twin": "DellCyberDetect",
     "port": 5192,
     "trace": "detect",
     "name": "Cyber Detect: the attacker outwaits the snapshots",
     "scenario": "dwell-exceeds-retention",
     "at": {
      "kind": "phase",
      "value": "verdict"
     },
     "label": "Dwell-exceeds-retention trace, paused at the verdict",
     "q": {
      "standard": "The attacker has corrupted data slowly for longer than the array's seven-day snapshot retention, so all seven retained snapshots are corrupted when content inspection runs. The administrator needs a restore point now. Which snapshot does Cyber Detect name as the last clean copy, and where does the recovery come from?",
      "novice": "An attacker has been quietly damaging data for more than a week, and the array only keeps a week of snapshots. So every snapshot it still has is damaged. Someone needs to restore right now. Which snapshot does the product say is safe?"
     },
     "options": [
      "The oldest snapshot, as the least damaged",
      "The newest snapshot, as the most complete",
      "None; recovery has to come from off the array"
     ],
     "answer": 2,
     "a": {
      "standard": "None. lastCleanSnapshot stays at -1 for the whole trace and the verdict reads no clean copy on this array. Naming the least-bad snapshot would be a false negative with a certificate on it, the one error the product exists to prevent. Recovery comes from the isolated PowerProtect Cyber Recovery vault, which holds replicated backup copies, not array snapshots, and recovers through a host inside the vault. That works only because the scenario assumes the volume was in the backup set and the vault keeps copies longer than the attacker waited. The data is saved, but the restored copy is strictly older, about 310 h against the baseline's 134 h. Hours and retention windows are illustrative, and the every-copy-suspicious sequence is this twin's reading, not a documented Dell walkthrough.",
      "novice": "None of them. The product refuses to call a damaged copy safe, even the least damaged one, because a wrong all-clear is the worst mistake it could make. The restore has to come from somewhere else: the separate, locked-away backup vault. That only works if this data was being backed up there and the vault keeps copies for longer than the attacker waited. The data is saved, but from an older point in time, so more recent work is lost. The hours in the model are illustrative."
     },
     "cite": [
      "DellCyberDetect/backend/tests/test_scenarios.py::test_a_corrupted_copy_is_never_certified_clean",
      "DellCyberDetect/backend/tests/test_scenarios.py::test_recovery_names_an_off_array_source",
      "DellCyberDetect/backend/tests/test_scenarios.py::test_the_price_is_the_recovery_point"
     ],
     "pins": [
      {
       "step": 6,
       "field": "lastCleanSnapshot",
       "value": -1
      },
      {
       "step": 6,
       "field": "snapshotsCorrupted",
       "value": 7
      },
      {
       "step": 6,
       "field": "verdict",
       "value": "no-clean-copy-on-array"
      },
      {
       "step": 7,
       "field": "recoverySource",
       "value": "powerprotect-vault"
      },
      {
       "step": 7,
       "field": "recoveryPointAgeHours",
       "value": 310
      }
     ]
    }
   ],
   "scenarioPins": [
    {
     "twin": "PhysicsResilience",
     "scenario": "rto-surprise",
     "step": -1,
     "field": "decisionHours",
     "value": 6
    },
    {
     "twin": "PhysicsResilience",
     "scenario": "rto-surprise",
     "step": -1,
     "field": "transferHours",
     "value": 55.6
    },
    {
     "twin": "PhysicsResilience",
     "scenario": "rto-surprise",
     "step": -1,
     "field": "rtoHours",
     "value": 62
    },
    {
     "twin": "PhysicsResilience",
     "scenario": "backups-arent-enough",
     "step": 239,
     "field": "vaultCopiesIntact",
     "value": 9
    },
    {
     "twin": "PhysicsResilience",
     "scenario": "backups-arent-enough",
     "step": 290,
     "field": "repoCopiesIntact",
     "value": 0
    },
    {
     "twin": "PhysicsResilience",
     "scenario": "backups-arent-enough",
     "step": 290,
     "field": "vaultCopiesIntact",
     "value": 9
    }
   ]
  },
  {
   "id": "M10",
   "title": "Running the estate",
   "core": true,
   "idea": {
    "standard": "Operations is where the architecture choices send their bills.",
    "novice": "How a system is built decides how much work it takes to run it later. This module shows where that work comes from."
   },
   "prereqs": [
    "M2",
    "M7"
   ],
   "background": {
    "standard": "iDRAC's out-of-band management, and clusters.",
    "novice": "The small management computer inside a server, which works whether or not the server itself is on, and the idea of a cluster: several machines run as one."
   },
   "objectives": [
    {
     "standard": "Follow telemetry to an insight.",
     "novice": "Follow a measurement from the equipment to a warning somebody can act on."
    },
    {
     "standard": "Contrast hyperconverged coupling (VxRail) with disaggregated pools (Private Cloud).",
     "novice": "Compare all-in-one servers, which arrive with their storage attached, against storage and computing bought separately."
    },
    {
     "standard": "Explain zero-touch as attestation first.",
     "novice": "Say why a new machine has to prove it is genuine before it is given anything to run."
    },
    {
     "standard": "Price manual against automated operations.",
     "novice": "Work out what doing the work by hand costs in hours against letting software do it."
    }
   ],
   "entries": [
    {
     "twin": "DellCloudIQ",
     "port": 5180,
     "trace": "pipeline",
     "name": "CloudIQ AIOps",
     "links": [
      {
       "kind": "tour",
       "id": "analyze-dip",
       "label": "Guided tour, at the health dip"
      },
      {
       "kind": "phase",
       "value": "detect",
       "label": "Pipeline trace, at detection"
      }
     ],
     "pageTitle": "CloudIQ Inside"
    },
    {
     "twin": "DellVxRail",
     "port": 5179,
     "trace": "firstrun",
     "name": "VxRail first run",
     "links": [
      {
       "kind": "tour",
       "id": "primary-election",
       "label": "Guided tour, at the primary election"
      },
      {
       "kind": "phase",
       "value": "primary",
       "label": "First-run trace, at the election"
      }
     ],
     "pageTitle": "VxRail Inside",
     "note": {
      "standard": "The score CloudIQ watched belongs to an estate somebody chose the shape of. This is the first shape: a cluster whose compute and storage arrive fused in one node and bring up together.",
      "novice": "The health score you just watched comes from equipment somebody chose. Here is the first choice: servers that arrive with their storage built in, so the two always come together."
     }
    },
    {
     "twin": "DellPrivateCloud",
     "port": 5198,
     "trace": "cloud",
     "name": "Dell Private Cloud",
     "links": [
      {
       "kind": "tour",
       "id": "storage-grows-alone",
       "label": "Guided tour, as storage grows alone"
      },
      {
       "kind": "tour",
       "id": "hypervisor-switch",
       "label": "Guided tour, at the hypervisor switch"
      },
      {
       "kind": "phase",
       "value": "growstorage",
       "label": "Cloud trace, as storage grows"
      }
     ],
     "pageTitle": "Dell Private Cloud Inside",
     "note": {
      "standard": "The same estate with the coupling taken out: compute, storage and network bought and grown separately under one control plane. Read it against VxRail rather than on its own, because the argument is about what each shape costs later.",
      "novice": "The same job built the other way: computing, storage and network bought separately and run from one place. Read it next to the page before it, not on its own."
     }
    },
    {
     "twin": "DellNativeEdge",
     "port": 5187,
     "trace": "onboard",
     "name": "NativeEdge zero-touch onboarding",
     "links": [
      {
       "kind": "tour",
       "id": "zero-touch",
       "label": "Guided tour, at zero touch"
      },
      {
       "kind": "phase",
       "value": "attest",
       "label": "Onboarding trace, at attestation"
      }
     ],
     "pageTitle": "NativeEdge Inside",
     "note": {
      "standard": "The same effort question away from the data centre: hundreds of sites with nobody technical on them. Dell renamed NativeEdge to Distributed Private Cloud in May 2026, so the twin's own sources carry both names; this is the edge platform, not the private-cloud stack in the entry above.",
      "novice": "The same question, now far from the data centre: hundreds of small sites with no IT staff. Dell renamed this product Distributed Private Cloud in May 2026, so both names turn up in the twin's sources. It is not the private cloud from the entry above."
     }
    },
    {
     "twin": "PhysicsFleet",
     "port": 5208,
     "name": "Fleet operations physics",
     "links": [
      {
       "kind": "scenario",
       "id": "three-node-trap",
       "title": "The 3-node trap",
       "label": "The 3-node trap",
       "how": {
        "standard": "Three nodes at FTT=1, with a node fault on day 20. The three-day exposure window passes in about a second of screen time, so do not try to catch the flag: the comparison table under the narration carries an exposure-days column, three against one on four nodes, and the event log records the day it opened and the day it closed. Press the four-node row in that table to load the second run.",
        "novice": "Three servers, and one of them breaks on day 20. The programs restart elsewhere in about two minutes, but the data has nowhere to put its second copy until the broken server is repaired three days later. Do not try to catch the red warning on screen: the table under the text has an exposure-days column, three against one, and the event log writes down the day the gap opened and the day it closed. Press the four-server row in that table to run it again."
       }
      },
      {
       "kind": "scenario",
       "id": "catalog-vs-artisanal",
       "title": "Catalog vs artisanal",
       "label": "Catalog vs artisanal",
       "how": {
        "standard": "Twelve nodes, two stacks, one control plane. Two figures on the page count different things: the quarter the second stack adds is of the monthly patch wave alone, 2.4 h becoming 3.0 h, while the table's 3.4 against 4.0 h a month is the whole rate, deploys and upkeep included. Then press the hand-built row and compare its deploy hours.",
        "novice": "Twelve servers running two software platforms from one console. Two figures on the page count different things: the extra quarter is on the monthly update round only, while the table's 3.4 against 4.0 hours a month is all the work. Then press the hand-built row to see what the same new workloads cost when nobody uses the ready-made menu."
       }
      }
     ],
     "pageTitle": "Cloud &amp; Edge Fleets &middot; Operations Simulator"
    }
   ],
   "predict": {
    "q": {
     "standard": "Private Cloud doubles its storage pool. What happens to its compute units?",
     "novice": "A private cloud buys twice as much storage. Does it also get more computing power?"
    },
    "options": [
     "They double too",
     "They go up a little",
     "Nothing: they stay the same"
    ],
    "answer": 2,
    "reveal": {
     "standard": "Nothing. Storage goes from 200 to 400 TB at growstorage and compute stays at 48 units. On a hyperconverged cluster with its drive bays full, that same need is met by adding a node, and a node brings processors whether or not you wanted them. VxRail answers that with Dynamic Nodes and vSAN Max, which separate storage from compute inside its own product line, so the contrast here is between two shapes rather than between two products.",
     "novice": "Nothing changes. Storage doubles and computing stays exactly where it was, because the two are bought separately. In an all-in-one design extra storage usually arrives with extra processors attached, although VxRail now sells options that split the two as well."
    },
    "cite": [
     "DellPrivateCloud/backend/tests/test_engine.py::test_compute_and_storage_scale_independently",
     "DellPrivateCloud/backend/tests/test_engine.py::test_nothing_scales_that_was_not_asked_for"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "How many VxRail nodes light during primary election?",
      "novice": "When the cluster picks the server that will run its manager, how many servers light up?"
     },
     "a": {
      "standard": "Exactly one, n1, which breaks the lockstep the other phases keep.",
      "novice": "One, the first server. Every other stage lights all four together; this is the one stage that does not."
     },
     "cite": [
      "DellVxRail/backend/tests/test_engine.py::test_primary_election_lights_exactly_one_node"
     ]
    },
    {
     "q": {
      "standard": "How many human actions does a NativeEdge site take?",
      "novice": "When new NativeEdge devices arrive at a site, how many times does somebody there have to do something?"
     },
     "a": {
      "standard": "One: power and a cable, at the power step. Nothing comes online until attestation establishes trust, and attestation is the longest stage.",
      "novice": "Once: plug each device into power and the network. Nothing starts running until every device has proved it is genuine, and that proof is the slowest stage of all."
     },
     "cite": [
      "DellNativeEdge/backend/tests/test_engine.py::test_exactly_one_human_action",
      "DellNativeEdge/backend/tests/test_engine.py::test_nothing_runs_before_trust_is_established",
      "DellNativeEdge/backend/tests/test_engine.py::test_attestation_is_the_longest_stage"
     ]
    },
    {
     "q": {
      "standard": "What does CloudIQ's health score do across the pipeline?",
      "novice": "What happens to CloudIQ's health score as the measurements travel through?"
     },
     "a": {
      "standard": "It starts at 100, dips to 71 at detect, and ends at 88 at notify: recovered, but not back to 100.",
      "novice": "It starts at 100, drops to 71 when the problem is found, and finishes at 88: better, but not back to perfect."
     },
     "cite": [
      "DellCloudIQ/backend/tests/test_engine.py::test_health_starts_perfect_dips_on_detection_then_recovers"
     ]
    },
    {
     "q": {
      "standard": "In the physics app, same fleet and same faults, run manually against automated: how many more admin hours does manual take?",
      "novice": "In the physics app, run the same servers with the same faults by hand and then with software. How much more time does the hand-run cost?"
     },
     "a": {
      "standard": "More than five times as many. The two runs are the VxRail ×8 automated and VxRail ×8 manual builds in the app's Build panel; read admin-hours total in the summary.",
      "novice": "More than five times as many hours. Load the two builds called VxRail ×8 automated and VxRail ×8 manual in the Build panel and compare the admin-hours total."
     },
     "cite": [
      "PhysicsFleet/backend/tests/test_engine.py::test_automation_is_an_order_of_magnitude"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellPrivateCloud",
     "step": 5,
     "field": "storage_tb",
     "value": 200
    },
    {
     "twin": "DellPrivateCloud",
     "step": 6,
     "field": "storage_tb",
     "value": 400
    },
    {
     "twin": "DellPrivateCloud",
     "step": 6,
     "field": "compute_units",
     "value": 48
    },
    {
     "twin": "DellCloudIQ",
     "step": 5,
     "field": "health_score",
     "value": 71
    },
    {
     "twin": "DellCloudIQ",
     "step": 8,
     "field": "health_score",
     "value": 88
    },
    {
     "twin": "DellNativeEdge",
     "step": 1,
     "field": "operator_actions",
     "value": 1
    },
    {
     "twin": "DellNativeEdge",
     "step": 7,
     "field": "operator_actions",
     "value": 1
    }
   ],
   "lab": {
    "twin": "PhysicsFleet",
    "port": 5208,
    "id": "headroom-for-the-last-day",
    "title": "Headroom for the last day",
    "difficulty": 1,
    "label": "Open the lab: Headroom for the last day",
    "goal": {
     "standard": "A cluster whose VMs grow every month takes a node fault early and another late. Make both faults short failovers with no open protection window, using as few nodes as you can. Protection needs somewhere to rebuild, and on the last day there is less room than on the first.",
     "novice": "A cluster keeps getting busier, and a server fails once early and once much later. Both failures should cost only a brief switch-over, with the data never left unprotected — and you should buy as few servers as possible. Rebuilding after a failure needs spare room, and the cluster has least spare room at the end."
    },
    "lever": {
     "standard": "Size against the last month's footprint plus one node's worth of rebuild capacity, not the first month's.",
     "novice": "Work out how full the cluster will be at the end, then add room for one server's worth of rebuilding."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsFleet/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsFleet/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "One endpoint in a NativeEdge estate is a Pro Max Plus workstation running a model with no network at all. The next module opens it and returns to the roofline from the first module.",
     "novice": "One of those edge machines could be a laptop running an AI model with no internet. Next: why that works, which goes back to the very first module."
    },
    "next": "M11"
   },
   "failures": [
    {
     "twin": "DellCloudIQ",
     "port": 5180,
     "trace": "pipeline",
     "name": "CloudIQ: connected, and no data",
     "scenario": "connected-no-data",
     "at": {
      "kind": "phase",
      "value": "stale"
     },
     "label": "Connected-no-data trace, paused two hours into the silence",
     "q": {
      "standard": "The Secure Connect Gateway passes its connection test and Dell's records list the new array under your site, but a firewall or proxy rule blocks the outbound telemetry upload. What Health Score does the app show for this system two hours later, and which side can fix it?",
      "novice": "A new storage array is registered with Dell's monitoring service and the connection test passes, but a firewall rule is quietly blocking the data it tries to send. Two hours later, what health score does the service show for it?"
     },
     "options": [
      "100, because nothing bad was detected",
      "A grey dash: no score at all; only the customer side can fix it",
      "A low score, and Dell's cloud reconnects by itself"
     ],
     "answer": 1,
     "a": {
      "standard": "No number at all. A system that has never delivered data has no score: the app draws a grey dash, and the portal's Connectivity view lists the array outside Connected, because Connected means successfully sending data. The cloud does not detect this by timing the silence. A new system can take up to an hour to show data, so the dash counts as a fault only after that, and someone has to look. Analytics, cybersecurity, the Assistant and notifications stay dark throughout: no insight is generated from missing data. Only the customer side can fix it (a proxy or firewall rule, DNS, or enabling collection on the array), because every connection is opened from the customer side. After the fix the backlog flows, analysis runs, and only then does a coloured score appear. The full backfill, the refused destination and the timings are illustrative.",
      "novice": "No score at all. The service shows a grey dash, because it never gives a health score to a system it has no data from. It does not raise an alarm either; someone has to notice the dash, and a new system can take up to an hour to show data anyway. None of the clever analysis runs while there is nothing to analyse. The fix has to come from your side, such as a firewall rule, because Dell's service never opens a connection into your network. Once data flows, the saved-up readings arrive, get analysed, and then a real score appears."
     },
     "cite": [
      "DellCloudIQ/backend/tests/test_scenarios.py::test_never_a_green_score_on_no_data",
      "DellCloudIQ/backend/tests/test_scenarios.py::test_no_insight_is_ever_generated_from_missing_data",
      "DellCloudIQ/backend/tests/test_scenarios.py::test_the_fix_comes_from_the_customer_side_and_flow_stays_one_way",
      "DellCloudIQ/backend/tests/test_scenarios.py::test_nothing_collected_is_dropped"
     ],
     "pins": [
      {
       "step": 5,
       "field": "scoreState",
       "value": "no-data"
      },
      {
       "step": 5,
       "field": "minutesWithoutData",
       "value": 120
      },
      {
       "step": 5,
       "field": "dataPoints",
       "value": 0
      },
      {
       "step": 9,
       "field": "scoreState",
       "value": "fresh"
      }
     ]
    },
    {
     "twin": "DellVxRail",
     "port": 5179,
     "trace": "firstrun",
     "name": "VxRail: the fifth node with the wrong image",
     "scenario": "node-add-mismatch",
     "at": {
      "kind": "phase",
      "value": "refused"
     },
     "label": "Node-add trace, paused where VxRail Manager refuses the node",
     "q": {
      "standard": "A fifth node arrives with a factory image (7.0.370) older than the running cluster (8.0.300), and the admin clicks Add. At the moment VxRail Manager refuses the node, how many hosts are in vSAN, how big is the datastore, and what has to be rolled back on the running cluster?",
      "novice": "A cluster of four servers is running 96 virtual machines. A fifth server arrives with older software and someone tries to add it. The cluster refuses it. At that moment, what has to be undone on the running cluster?"
     },
     "options": [
      "Five hosts, 150 TB, and the vSAN claim has to be rolled back",
      "Four hosts, 120 TB, and nothing to roll back",
      "Four hosts, 120 TB, and the VMs pause while the check runs"
     ],
     "answer": 1,
     "a": {
      "standard": "Four hosts, 120 TB, and nothing to roll back. The compatibility precheck is read-only and the Add VxRail Hosts wizard applies nothing until Finish, so the refusal comes before any cluster IP, vSphere membership or vSAN disk claim, and the 96 VMs never notice. What the refusal costs is time on node 5: the RASR re-image, the longest stage. Capacity moves once, to 150 TB, after the retry's check passes. One caveat: for version pairs that Dell's Node Addition Matrix (KB 000012298) supports, recent releases level the node up during expansion instead of refusing it; this trace assumes an unsupported pair (7.0.x into 8.0.x). Versions, TB, VM count and timings are illustrative.",
      "novice": "Nothing. The check that refuses the new server only reads; it changes nothing on the running cluster. So there are still four servers sharing 120 TB, and the 96 virtual machines never notice. The cost is time on the new server, which has to have its software reinstalled to match, and that is the slowest part. Only after it passes the check a second time does it join, and the storage grows once, to 150 TB. For some version pairs Dell's tools upgrade the new server automatically instead of refusing it; this model assumes a pair where that is not supported."
     },
     "cite": [
      "DellVxRail/backend/tests/test_nodeadd.py::test_a_mismatched_node_never_joins_vsan",
      "DellVxRail/backend/tests/test_nodeadd.py::test_the_refusal_comes_before_the_node_touches_vsan",
      "DellVxRail/backend/tests/test_nodeadd.py::test_the_running_cluster_is_untouched_throughout",
      "DellVxRail/backend/tests/test_nodeadd.py::test_the_datastore_never_shrinks_and_grows_exactly_once"
     ],
     "pins": [
      {
       "step": 4,
       "field": "vsanNodes",
       "value": 4
      },
      {
       "step": 4,
       "field": "datastoreTb",
       "value": 120
      },
      {
       "step": 4,
       "field": "vmsRunning",
       "value": 96
      },
      {
       "step": 4,
       "field": "nodeVersion",
       "value": "7.0.370"
      },
      {
       "step": 4,
       "field": "clusterVersion",
       "value": "8.0.300"
      },
      {
       "step": 10,
       "field": "datastoreTb",
       "value": 150
      },
      {
       "agg": "max",
       "field": "mismatchedNodesInVsan",
       "value": 0
      }
     ]
    },
    {
     "twin": "DellNativeEdge",
     "port": 5187,
     "trace": "onboard",
     "name": "NativeEdge: one device fails attestation",
     "scenario": "attestation-fails",
     "at": {
      "kind": "phase",
      "value": "quarantine"
     },
     "label": "Attestation-fails trace, paused at the quarantine",
     "q": {
      "standard": "Four devices are plugged in at a site and one fails attestation: its firmware measurement or ownership voucher does not match. When does the site's workload start running on the other three, compared with the happy path? And how many on-site human actions does the trace count by the end?",
      "novice": "Four new devices are plugged in at a shop. One of them cannot prove it is genuine. Do the other three have to wait for it before they start working? And how many times does a person on site have to do something by the end?"
     },
     "options": [
      "Later than the happy path; one action",
      "At the same time; two actions under two names",
      "Not until the bad unit is replaced; two actions"
     ],
     "answer": 1,
     "a": {
      "standard": "At exactly the same time. Trust is a per-device verdict, so the bad unit is quarantined (3 of 4 endpoints online, nothing ever sent to it) while the healthy three onboard, take their blueprint and workload, and reach managed on the happy path's clock, before any recovery begins. The on-site count ends at two under two names: operatorActions = 1 (power and a cable) and recoveryActions = 1 (the swap). The administrator's support case with Dell is central work, described but not counted, and the replacement attests from scratch before it receives anything. Honest caveat: Dell's KB documents the voucher-mismatch event only with an Orchestrator-side cause fixed by a central script. A single device failing alone, the word quarantine, and all timings including the three-day replacement are illustrative. One reading note: the link pauses on the quarantine step itself, where devices trusted already reads 3 of 4 while endpoints online still reads 0 of 4. The Orchestrator claims those three on the next step, so press Step once to watch the counter move.",
      "novice": "They do not wait. Each device is judged separately, so the one that fails is set aside and sent nothing, while the other three are set up and start working exactly as fast as if nothing had gone wrong. By the end a person on site has acted twice: once to plug everything in, and once to swap the bad device. The replacement has to prove itself from scratch before it gets anything. The timings, including three days for the replacement to arrive, are illustrative, and the word quarantine is this model's, not Dell's. One thing to watch on screen: the link pauses at the moment the failed device is set aside, where devices trusted already says 3 of 4 but endpoints online still says 0 of 4. Press Step once and the online count moves to three."
     },
     "cite": [
      "DellNativeEdge/backend/tests/test_scenarios.py::test_one_bad_device_never_blocks_the_estate",
      "DellNativeEdge/backend/tests/test_scenarios.py::test_nothing_is_deployed_to_an_unattested_device",
      "DellNativeEdge/backend/tests/test_scenarios.py::test_human_actions_are_counted_honestly"
     ],
     "pins": [
      {
       "step": 4,
       "field": "endpointsOnline",
       "value": 3
      },
      {
       "step": 10,
       "field": "endpointsOnline",
       "value": 4
      },
      {
       "step": 10,
       "field": "operatorActions",
       "value": 1
      },
      {
       "step": 10,
       "field": "recoveryActions",
       "value": 1
      }
     ]
    }
   ]
  },
  {
   "id": "M11",
   "title": "Inference at the edge",
   "core": true,
   "idea": {
    "standard": "A model that fits in the card's own memory crosses the link once; after that the token rate is set by that memory's bandwidth, because decode is memory-bound.",
    "novice": "The whole model fits in the memory on the AI card, so it is copied there once and never sent again. From then on, how fast the answer appears depends on how fast the card can read its own memory."
   },
   "prereqs": [
    "M1"
   ],
   "background": {
    "standard": "Inference is a trained model in use: answering, rather than learning. The edge here means the machine in front of you rather than a datacenter, and this module's machine is a 16-inch laptop with an add-in inference card. Generation runs in two stages: prefill reads the whole prompt at once, then decode writes the answer one token at a time, a token being a short piece of a word. The KV cache (key and value) is the running record of everything said so far, and decode re-reads it for every new token.",
    "novice": "Inference means using an AI model that has already been trained: it answers questions rather than learning from them. The edge means the machine in front of you rather than a computer in a datacenter — here, a laptop with an extra chip inside it built only for running AI models. Answering happens in two stages. First the machine reads your whole question at once. Then it writes the answer one small piece at a time; those pieces are called tokens. While it writes, it keeps notes on everything said so far, called the KV cache, and re-reads those notes before every new piece."
   },
   "objectives": [
    {
     "standard": "Say why 61 GB of weights cross the PCIe link once and never again, and what the card's 64 GB has to do with it.",
     "novice": "Say why the model travels to the AI card one time only, and why the size of the card's memory decides it."
    },
    {
     "standard": "Connect decode to the memory-bound regime: each token re-reads a large working set for very few multiply-adds, so intensity sits below the ridge point.",
     "novice": "Explain why writing an answer is held up by fetching numbers from memory rather than by the arithmetic itself."
    },
    {
     "standard": "Separate token rate from tokens per joule, and engine watts from system watts.",
     "novice": "Tell apart how fast an engine writes and how much energy each piece of the answer costs — and see why counting the whole machine changes the second answer."
    }
   ],
   "entries": [
    {
     "twin": "DellProMaxPlus",
     "port": 5186,
     "pageTitle": "Dell Pro Max Plus Inside",
     "trace": "inference",
     "name": {
      "standard": "Pro Max Plus with a discrete NPU",
      "novice": "A laptop with an AI card inside it"
     },
     "note": {
      "standard": "The whole argument in one trace: a model compiled for this card, moved across PCIe once, and then answering with the link at zero. Watch the PCIe traffic row in the Telemetry panel throughout.",
      "novice": "This model shows the laptop loading a very large AI model onto its AI card and then answering questions. Keep an eye on the row called PCIe traffic — it is the traffic between the laptop and the card."
     },
     "links": [
      {
       "kind": "tour",
       "id": "weights-cross-once",
       "label": {
        "standard": "Guided tour, as the weights cross once",
        "novice": "Narrated walk-through, at the moment the model moves"
       },
       "how": {
        "standard": "The tour opens at the beat where 61 GB of weights stream from the SSD into the card's memory. Two beats back, Three rooms and one narrow door, lays out the host side, the card side and the PCIe strip between them, if you want the geography first.",
        "novice": "The walk-through opens at the moment the model is copied onto the card. If you would rather see the layout first, press Previous twice to reach the beat called Three rooms and one narrow door, which names the three parts and the narrow connection between them."
       }
      },
      {
       "kind": "phase",
       "value": "load",
       "label": {
        "standard": "Inference trace, at the model load",
        "novice": "The sequence, paused while the model is being copied"
       },
       "how": {
        "standard": "The Telemetry panel's PCIe traffic row reads 52 Gb/s here and 0 on every other step of the trace. The twin is honest about that figure at the higher reading levels: 52 Gb/s is about 6.5 GB/s, the shape of an SSD read rather than a PCIe ceiling, so what is modelled is the drive feeding the link. It is illustrative either way.",
        "novice": "The row called PCIe traffic reads 52 gigabits a second on this step, and zero on every other step. The number is an illustration, not a measurement."
       }
      },
      {
       "kind": "phase",
       "value": "offline",
       "label": {
        "standard": "Inference trace, with the network unplugged",
        "novice": "The last step, with the network unplugged"
       },
       "how": {
        "standard": "This is the last step. Press Back once to reach the step before it and compare the Telemetry rows — Back walks the cursor the other way, so the comparison costs nothing.",
        "novice": "This is the last step of the sequence. Press the button called Back once to see the step before it, then compare the numbers. Back moves one step backwards, so you do not have to play the whole thing again."
       }
      }
     ]
    },
    {
     "twin": "GPU",
     "port": 5173,
     "pageTitle": "GPU Matmul Visualizer",
     "name": {
      "standard": "GPU die simulator",
      "novice": "A simulator of a graphics chip"
     },
     "note": {
      "standard": "Why decode is memory-bound is easier to see on a chip than on a laptop, so the module borrows the roofline twin back for one reading. Nothing here is the Pro Max Plus; it is the same arithmetic, on a die you can watch.",
      "novice": "The reason writing an answer is slow is easier to see on this chip simulator than on the laptop, so the course comes back to it for one measurement. It is a different machine — the same idea, drawn small."
     },
     "links": [
      {
       "kind": "root",
       "label": {
        "standard": "Open the simulator, on the token-decode workload",
        "novice": "Open the chip simulator"
       },
       "how": {
        "standard": "Set Matrix size N to 8 — the flip is not visible at the default 4, where every cache length is already below the ridge — and switch the workload to LLM token decode. The controls remember their last settings, so check Precision is fp32 and Prefill is unticked. Now drag KV cache length. At 8 the token intensity reads 0.550 against a ridge point of 0.50, compute-bound; the regime turns over between 11 and 12, and by 16 it is 0.446 and memory-bound, reaching 0.313 at 64. Nothing about the die changed: the cache grew, the re-read grew, the arithmetic did not. Two regime lines sit on the page and they are scoped differently — regime (this token) grades the token being decoded, regime (whole trace) in the Roofline box grades the run — and the info dot beside the first says so. The KV length counter reads one higher than the slider, because each token appends its own key and value before it attends.",
        "novice": "First set the slider called Matrix size N to 8, then change the workload to LLM token decode, which is a model writing an answer. The controls remember what you last chose, so check Precision reads fp32 and the Prefill box is unticked. Now drag the slider called KV cache length. At 8 the line called intensity reads 0.550 and the chip is called compute-bound — busy with arithmetic. Keep dragging: around 12 it turns over, at 16 it reads 0.446 and the chip is memory-bound — waiting for data — and at 64 it reads 0.313. The chip never changed. The notes on the conversation got longer, so there is more to fetch for the same amount of arithmetic. That is the whole lesson. Two lines on the page say memory-bound or compute-bound: one grades the piece being written now, the other grades the whole run, and a small i beside the first explains why they can differ."
       }
      }
     ]
    },
    {
     "twin": "PhysicsClient",
     "port": 5204,
     "pageTitle": "Client Devices &middot; Power &amp; Thermal Simulator",
     "name": {
      "standard": "Client device physics",
      "novice": "A model of the power and heat inside a laptop"
     },
     "note": {
      "standard": "Rate and efficiency are different questions, and this is where they separate. Two honesty notes before you read the table. This build fits a 115 W GPU and the inference card in one chassis, which the Pro Max Plus twin's catalog does not offer — there the card takes the discrete GPU's place, so this is an experiment rather than a machine you can buy. And all three legs run the same ~13B-class model at the same 4-bit weight precision, so the rows compare silicon rather than quantization. That also means the card's strongest argument is missing here: the 109-billion-parameter model of the first twin, 61 GB of weights, would not fit a laptop GPU's memory at all, and a comparison every engine can run cannot show that.",
      "novice": "How fast an engine writes and how little energy it uses are two different questions, and this model separates them. Two warnings before you read the table. This laptop has both a big graphics chip and the AI card fitted at once, which you cannot order — in the real machine the card goes in the graphics chip's place, and they are put together here only so the two can be compared. And all three runs use the same medium-sized model, kept in memory the same way, so what the table compares is the chips. That leaves out the AI card's best argument: the laptop's own model from the first link, 61 gigabytes of it, would not fit inside a laptop graphics chip's memory at all, and a test that all three chips can run cannot show that."
     },
     "links": [
      {
       "kind": "scenario",
       "id": "three-engines",
       "title": "Same model, three engines",
       "label": {
        "standard": "Same model, three engines",
        "novice": "The same model run on three different chips"
       },
       "how": {
        "standard": "One battery, one model, three engines in turn: the CPU, then the GPU at t+400 s, then the NPU at t+800 s, 1200 s in all. It opens already playing at ×10 — press ×60, or drag the timeline, to reach the end of each leg. Then read Results by engine, whose columns are tok/s, tok/J engine and tok/J system. Engine watts are the chip alone; system watts are the whole machine, display and fans included, and that is the column battery life follows.",
        "novice": "The machine runs the same model on three different chips, one after another, on battery: first the ordinary processor, then the graphics chip, then the AI card. The run is twenty sim-minutes long and opens already playing at ten times speed — press ×60, or drag the timeline, to reach the end of each part. Then read the table called Results by engine. It has two columns for energy: tok/J engine counts only the chip doing the work, tok/J system counts the whole laptop. The second one is what your battery actually pays."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "One laptop runs one model on its CPU, its GPU and its inference card in turn. The GPU generates the most tokens per second. Which engine gets the most tokens out of a joule?",
     "novice": "One laptop runs the same model on three different chips in turn. The graphics chip writes the answer fastest. Which chip gets the most words out of the least energy?"
    },
    "options": [
     {
      "standard": "The GPU — it is fastest, and finishing sooner spends less energy",
      "novice": "The graphics chip — it is fastest, and finishing sooner uses less energy"
     },
     {
      "standard": "About the same: the display, memory and fans dominate either way",
      "novice": "All three about the same: the screen, memory and fans use most of it anyway"
     },
     {
      "standard": "The inference card, by roughly two to one on the chip's own watts",
      "novice": "The AI card, by about two to one if you count only the chip doing the work"
     },
     {
      "standard": "The CPU, because it never leaves its sustained power limit",
      "novice": "The ordinary processor, because it never draws much power"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "The inference card. On the chip's own watts it returns 0.75 tok/J against the GPU's 0.39, about 1.9 to one. Counted across the whole machine the lead narrows to 0.38 against 0.30, about 1.3 to one, because the display, memory, storage and fans draw power whichever chip is working — and the system figure is the one that sets battery life. Rate is a separate question, and the GPU wins it: 39.2 tok/s against 30.0, with the CPU at 6.0. All figures illustrative.",
     "novice": "The AI card. Counting only the chip doing the work, it gets about twice as many words per unit of energy as the graphics chip (0.75 against 0.39). Counting the whole laptop, its lead shrinks to about a third more (0.38 against 0.30), because the screen, memory and fans draw power whatever is working. Speed is a different question, and the graphics chip wins that one: 39.2 words a second against 30.0, with the ordinary processor far behind at 6.0. The numbers are illustrations."
    },
    "cite": [
     "PhysicsClient/backend/tests/test_engine.py::test_npu_wins_tokens_per_joule"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Across the whole inference trace, on which steps is PCIe traffic above zero?",
      "novice": "During the whole sequence, when is there any traffic between the laptop and the AI card?"
     },
     "a": {
      "standard": "One step only: the load, at 52 Gb/s (illustrative). Every other step reads 0, including all of decode. The weights are never evicted either — resident holds at 61 GB of the card's 64 GB from the load onwards.",
      "novice": "Only once, while the model is being copied across. After that the traffic row reads zero for the rest of the sequence, including every step where the machine is writing an answer. The model stays on the card: 61 gigabytes of its 64."
     },
     "cite": [
      "DellProMaxPlus/backend/tests/test_engine.py::test_weights_cross_the_link_exactly_once",
      "DellProMaxPlus/backend/tests/test_engine.py::test_weights_are_monotonic_and_never_evicted"
     ]
    },
    {
     "q": {
      "standard": "What changes at the final offline step, when the network is unplugged? Compare it with the step before, using Back.",
      "novice": "The last step unplugs the network. What changes? Press Back once to see the step before it and compare."
     },
     "a": {
      "standard": "Nothing. Generation rate stays at 21 tok/s and card power at 67 W, the same as the step before; PCIe traffic was already 0. Nothing after the load depended on anything outside the chassis, so there is nothing for the network to take away.",
      "novice": "Nothing at all. The answer is still being written at 21 pieces a second and the card still draws 67 watts, exactly as on the step before. Nothing after the model was loaded needed anything outside the laptop."
     },
     "cite": [
      "DellProMaxPlus/backend/tests/test_engine.py::test_disconnecting_the_network_changes_nothing"
     ]
    },
    {
     "q": {
      "standard": "Why is decode memory-bound, and what does lengthening the KV cache do to the number that settles it?",
      "novice": "Why is writing the answer limited by memory rather than by arithmetic, and what happens when the model's notes get longer?"
     },
     "a": {
      "standard": "Each token re-reads a large working set — the active weights plus the KV cache, the record of the conversation so far — for very few multiply-adds, so arithmetic intensity falls below the die's ridge point. Lengthening the cache pushes it down: on the simulator at N 8, token intensity reads 0.550 at a cache of 8, above the 0.50 ridge and compute-bound, and 0.446 at 16 and 0.313 at 64, memory-bound. A long conversation is what moves a decode step across the ridge, and the die never changed.",
      "novice": "To write each piece of the answer the chip has to read a lot of numbers — part of the model, plus all the notes it has kept on the conversation — and then do very little arithmetic with them, so it spends its time fetching. The longer the notes, the worse that gets. On the simulator the ratio starts at 0.550, above the chip's break-even of 0.50, and falls to 0.446 and then 0.313 as the notes grow. A long conversation is what tips it over, not a different chip."
     },
     "cite": [
      "GPU/backend/tests/test_llm.py::test_intensity_pinned_fall_and_monotone_decrease",
      "GPU/backend/tests/test_llm.py::test_regime_flips_across_the_ridge"
     ]
    }
   ],
   "pins": [
    {
     "twin": "DellProMaxPlus",
     "step": 2,
     "field": "link_gbps",
     "value": 52
    },
    {
     "twin": "DellProMaxPlus",
     "step": 5,
     "field": "link_gbps",
     "value": 0
    },
    {
     "twin": "DellProMaxPlus",
     "step": 6,
     "field": "tokens_per_second",
     "value": 21
    },
    {
     "twin": "DellProMaxPlus",
     "step": 7,
     "field": "tokens_per_second",
     "value": 21
    },
    {
     "twin": "DellProMaxPlus",
     "step": 6,
     "field": "npu_watts",
     "value": 67
    },
    {
     "twin": "DellProMaxPlus",
     "step": 7,
     "field": "npu_watts",
     "value": 67
    },
    {
     "twin": "DellProMaxPlus",
     "step": 7,
     "field": "weights_resident_gb",
     "value": 61
    }
   ],
   "scenarioPins": [
    {
     "twin": "PhysicsClient",
     "scenario": "three-engines",
     "step": 799,
     "field": "tokensPerS",
     "value": 39.2,
     "tol": 0.05
    },
    {
     "twin": "PhysicsClient",
     "scenario": "three-engines",
     "step": 799,
     "field": "tokensPerJoule",
     "value": 0.39,
     "tol": 0.005
    },
    {
     "twin": "PhysicsClient",
     "scenario": "three-engines",
     "step": 799,
     "field": "systemTokensPerJoule",
     "value": 0.3,
     "tol": 0.005
    },
    {
     "twin": "PhysicsClient",
     "scenario": "three-engines",
     "step": -1,
     "field": "tokensPerS",
     "value": 30.0,
     "tol": 0.05
    },
    {
     "twin": "PhysicsClient",
     "scenario": "three-engines",
     "step": -1,
     "field": "tokensPerJoule",
     "value": 0.75,
     "tol": 0.005
    },
    {
     "twin": "PhysicsClient",
     "scenario": "three-engines",
     "step": -1,
     "field": "systemTokensPerJoule",
     "value": 0.38,
     "tol": 0.005
    },
    {
     "twin": "PhysicsClient",
     "scenario": "three-engines",
     "step": 399,
     "field": "tokensPerS",
     "value": 6.0,
     "tol": 0.05
    }
   ],
   "lab": {
    "twin": "PhysicsClient",
    "port": 5204,
    "id": "charge-while-you-play",
    "title": "Charge while you play",
    "difficulty": 1,
    "label": "Open the lab: Charge while you play",
    "goal": {
     "standard": "A half-hour session from a low pack: deliver compute throughout and still finish charged, with the battery never discharging and nothing throttling. The supply identity this module used is the constraint — adapter plus battery equals system plus charge, and the charge term is what is left over.",
     "novice": "The laptop starts with a nearly empty battery and has half an hour of work to do. It must do real work the whole time, must never run the battery down while plugged in, must not get so hot that it slows itself, and must end up much more charged than it started. Whatever the charger has left after running the machine is what goes into the battery."
    },
    "lever": {
     "standard": "The adapter is a hard ceiling; thermal mode and the load dials decide how much of it the system takes, and the remainder is the charge rate.",
     "novice": "The charger can only give so much. Everything the machine uses comes off the top, and the rest charges the battery."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsClient/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsClient/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "The Pro Max Plus wins by refusing to move data. An AI factory cannot refuse: its data has to arrive, and when it does not, every other module's hardware waits. The capstone couples them all.",
     "novice": "The laptop wins by never moving its data. A giant AI factory has to move data all the time, and when data is late, everything waits. The last module puts all the pieces together."
    },
    "next": "M12",
    "also": [
     {
      "module": "N6",
      "text": {
       "standard": "The same argument on a robot, a medical display and a car, where the deadline is physical, is in the NVIDIA track.",
       "novice": "The NVIDIA track makes the same point for a robot, a hospital screen and a car, where being late is a safety problem."
      }
     }
    ]
   }
  },
  {
   "id": "M12",
   "title": "Capstone: stand up an AI factory",
   "core": true,
   "idea": {
    "standard": "GPUs sit idle because data did not arrive, and that coupling decides the whole factory.",
    "novice": "In an AI factory the expensive GPUs often sit waiting because the data is late. That link between parts decides how well the whole place works."
   },
   "prereqs": [
    "M4",
    "M5",
    "M7",
    "M8"
   ],
   "background": {
    "standard": "Everything so far; the security module is recommended. Two words the compute map leads with, which no earlier module defines: an eight-GPU server carries its GPUs on an HGX baseboard, NVIDIA's carrier board, in a bolted-down socket called SXM that lets one chip draw far more power than a plug-in card could. The instruments read DC power (what the machine draws after its supplies have converted the wall's alternating current) and wall or busbar power (what the building pays for, the busbar being the rack's DC power rail). On the factory dashboard, PUE is building power divided by IT power, MTBF is mean time between failures, a checkpoint is a saved copy of the training state, and $ per million tokens divides energy plus amortized capex — the purchase price of the racks spread over their service life — by the tokens produced so far.",
    "novice": "Everything so far; the security module is recommended. Two words the compute picture opens with: the eight graphics chips in an AI server sit on one carrier board, which NVIDIA calls HGX, in a bolted-down socket called SXM that lets each chip draw far more power than a plug-in card could. The meters show DC power, which is what the machine itself draws, and wall power, which is what the building is billed for. On the factory dashboard, PUE is total building power divided by computer power, MTBF is the average time between breakdowns, a checkpoint is a saved copy of the half-trained model, and the cost tile spreads the price of the racks over their working life and adds the electricity, then divides by the work done so far."
   },
   "objectives": [
    {
     "standard": "Reason from coupled subsystems to the six headline instruments.",
     "novice": "Follow how one part of the factory changes the six big numbers on the dashboard."
    },
    {
     "standard": "Show that starvation, checkpoint cost and the power budget come out of the trace rather than being set as parameters.",
     "novice": "Show that waiting GPUs, the cost of saving work, and the power limit all fall out of the model rather than being typed in."
    },
    {
     "standard": "Map a real deployment onto the modules, and say which blocks the public sources do not cover.",
     "novice": "Match a real data centre to the models you have played, and notice which parts the public reports say nothing about."
    }
   ],
   "entries": [
    {
     "twin": "PhysicsAIFactory",
     "port": 5219,
     "pageTitle": "Dell AI Factory — Capstone Simulator",
     "name": "AI factory capstone",
     "note": {
      "standard": "Two clocks, and they are not the same clock. The six tiles across the top follow the playback cursor; the Run summary on the right is computed over the whole run and is filled in before you press play. The cursor is an hour: the slider under the transport buttons reads hour N of 480, and every question below asks for an hour, not a day.",
      "novice": "Two sets of numbers, and they do not mean the same thing. The six big tiles at the top follow wherever you have paused. The Run summary on the right is the total for the whole run and is already filled in before you press play. The slider under the play buttons says which hour you are on; every question here asks for an hour."
     },
     "links": [
      {
       "kind": "scenario",
       "id": "stand-up",
       "title": "Stand up an AI factory",
       "label": "Stand up an AI factory",
       "how": {
        "standard": "Drag the scrubber to hour 112 — the first training token. Tokens per second sat at zero for every hour before it while the cost tile kept charging: about $78 k by then, all of it hardware amortization. Ask yourself which of the three waits (72 h procurement, 2 h per rack to install, 24 h of bring-up) you would shorten first.",
        "novice": "Drag the slider to hour 112, the moment the first work gets done. Nothing was produced before that, but the cost meter was running the whole time: about $78 k spent before a single token. Three waits make up those 112 hours — getting the hardware, installing the racks, and testing. Which would you shorten?"
       }
      },
      {
       "kind": "scenario",
       "id": "starved-cluster",
       "title": "The starved cluster",
       "label": "The starved cluster",
       "how": {
        "standard": "Pause at hour 249, note tokens per second, facility MW and $ / Mtok, then move to hour 300 and read the same three. Tokens fall 33,173 → 11,514 per second; facility power falls only 0.90 → 0.69 MW; the cost tile moves 11.42 → 12.19 and reaches 13.85 by hour 480. The cost tile is a running average over the whole run so far, so it drifts rather than steps — the answer below works out what the hour-by-hour cost really did.",
        "novice": "Pause at hour 249 and write down the three numbers: work per second, building power, and cost per million words. Then move to hour 300 and read them again. The work more than halves, the power barely moves, and the cost creeps up rather than jumping, because that tile is an average of the whole run so far."
       }
      },
      {
       "kind": "scenario",
       "id": "checkpoint-goldilocks",
       "title": "Checkpoint Goldilocks",
       "label": "Checkpoint Goldilocks",
       "how": {
        "standard": "Set the checkpoint interval in the build panel to 5, then 60, then 480 minutes, and read tokens produced in the Run summary each time: 187.7 B, 190.5 B, 182.7 B. Leave it at 480 to watch the event log, which is the only place in this app where a rollback is visible.",
        "novice": "Set the saving interval in the build panel to 5 minutes, then 60, then 480, and read tokens produced in the Run summary each time: 187.7, 190.5, 182.7 billion. Leave it at 480 and watch the event log — this is the one place where you can see work being thrown away."
       }
      },
      {
       "kind": "scenario",
       "id": "warm-day",
       "title": "Warm day at 90% of budget",
       "label": "Warm day at 90% of budget",
       "how": {
        "standard": "Watch the facility tile flip to CAPPED at hour 250 and back at hour 350; the log marks both. Then make the counterfactual the page does not show: note tokens produced (142.1 B), raise the facility budget slider to 1.05 MW, and read it again (142.8 B, nothing capped).",
        "novice": "Watch the building-power tile say CAPPED from hour 250 to hour 350; the log marks both moments. The page never shows you what would have happened otherwise, so make it yourself: note tokens produced (142.1 billion), then raise the facility budget slider to 1.05 MW and read it again (142.8 billion, nothing capped)."
       }
      }
     ]
    },
    {
     "twin": "PhysicsCompute",
     "port": 5205,
     "pageTitle": "AI Compute &middot; Power &amp; Thermal Simulator",
     "name": "AI compute physics",
     "note": {
      "standard": "The same starvation one machine down, where it is measured in watts rather than megawatts. The header's kW figure is DC power, and it is still climbing when the page opens: about 7.35 kW on arrival, settling near 7.6 kW once the fans have ramped. After the data feed is cut it falls to about 5.5 kW while tokens per second fall 960 → 288 — and roughly 340 W of that fall is fans slowing down, not GPUs computing less.",
      "novice": "The same starvation inside one machine, where the numbers are in kilowatts instead of megawatts. The kW in the header is what the machine draws, and it is still rising as the page opens: about 7.35 kW at first, settling near 7.6 kW once the fans are up to speed. After the data is cut it drops to about 5.5 kW while the work falls from 960 to 288 per second — and a good part of that drop is the fans slowing, not the chips doing less."
     },
     "links": [
      {
       "kind": "scenario",
       "id": "starved",
       "title": "Starved GPUs",
       "label": "Starved GPUs",
       "how": {
        "standard": "Let it run past the cut at t+300 s and compare the header before and after. Turn Explain mode on and read the power-chain card under DC power, wall / busbar and GPU power: it is the tile group this comparison rests on.",
        "novice": "Let it play past the moment the data is cut, about five minutes in, and compare the header before and after. Turn Explain mode on and read the card under the power numbers — it explains what DC power and wall power mean."
       }
      }
     ]
    },
    {
     "twin": "CustomerSetup",
     "name": "Real deployments drawn with the twins",
     "links": [
      {
       "kind": "setup",
       "path": "xAI-Colossus/setup.html",
       "label": "xAI Colossus"
      },
      {
       "kind": "setup",
       "path": "TACC-Horizon/setup.html",
       "label": "TACC Horizon"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "Storage delivers half the data the GPUs demand. What happens to tokens per second, and what happens to power?",
     "novice": "The storage can only deliver half the data the GPUs want. What happens to the amount of work done, and to the electricity bill?"
    },
    "options": [
     "Both fall by half",
     "Tokens fall by about half; power barely falls",
     "Tokens hold, because GPUs queue the work"
    ],
    "answer": 1,
    "reveal": {
     "standard": "Tokens per second fall with the supply and GPU idle due to data rises to match. Power does not follow: a starved GPU busy-waits and still draws most of its power, which is where the waste comes from. In the twin's own run the cut is deeper than half — 33,173 → 11,514 tokens per second, idle 65% — while facility power falls only 0.90 → 0.69 MW. Read the cost consequence carefully: the $ / Mtok tile is a running average over the whole run so far, so it only drifts from $11.42 at hour 249 to $13.85 by hour 480. The hour-by-hour cost nearly triples. Before the cut the factory spends about $757 an hour (0.898 MW at $0.08/kWh, plus eight racks at $3.0 M over four years) for 119 Mtok an hour, or $6.34 per million; after it, about $740 an hour for 41 Mtok, or $17.86. Take the tile's $11.4 → $13.9 into a capacity plan and you understate the cost of under-provisioning storage by roughly three times. All dollar figures here are illustrative.",
     "novice": "The work drops as far as the data does, and the GPUs spend the rest of their time waiting. The electricity bill barely moves, because a waiting GPU still uses most of its power — that is the waste. In the model's own run the work falls from 33,173 to 11,514 per second while building power falls only from 0.90 to 0.69 MW. Be careful with the cost tile: it is an average of the whole run so far, so it creeps from $11.42 to $13.85 and hides how bad the change was. Hour by hour, the real cost of the work goes from about $6.34 per million to about $17.86 — nearly three times worse. The dollar figures are made up for teaching."
    },
    "cite": [
     "PhysicsAIFactory/backend/tests/test_engine.py::test_starvation_emerges_from_the_arithmetic",
     "PhysicsAIFactory/backend/tests/test_engine.py::test_starvation_cuts_tokens_far_more_than_power",
     "PhysicsCompute/backend/tests/test_engine.py::test_data_starvation_cuts_tokens_more_than_watts"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Checkpoint every 5, 60 or 480 minutes: which run finishes with the most tokens, and why does the build panel's own optimum of about 29 minutes not beat it?",
      "novice": "Save the work every 5, 60 or 480 minutes: which run ends with the most done, and why does the panel's suggestion of about 29 minutes not do better?"
     },
     "a": {
      "standard": "60 minutes, at 190.5 B, against 187.7 B at 5 and 182.7 B at 480. Saving every five minutes taxes every training hour; saving every eight hours throws away up to eight hours of work at each failure. The panel computes a Young/Daly optimum near 29 minutes and warns when you stray far from it, but 29 scores 190.2 B — a shade below 60 — because this engine advances in whole hours, so any rollback shorter than an hour rounds away and every interval at or under 60 minutes scores the same within noise. The panel's own warning text says so.",
      "novice": "60 minutes wins, with 190.5 billion, against 187.7 at 5 minutes and 182.7 at 480. Saving every five minutes costs you time in every hour of training; saving every eight hours means each breakdown throws away up to eight hours. The panel suggests about 29 minutes and it is not wrong — 29 scores 190.2 billion — but this model counts in whole hours, so anything under an hour looks the same to it."
     },
     "cite": [
      "PhysicsAIFactory/backend/tests/test_engine.py::test_checkpoint_goldilocks_interior_optimum"
     ]
    },
    {
     "q": {
      "standard": "On the warm day, can facility power exceed the budget, and what did the warm spell cost?",
      "novice": "On the warm day, can the building use more power than it is allowed, and what did the warm spell cost?"
     },
     "a": {
      "standard": "No. The engine sheds GPU clocks so facility power sits exactly on the 0.95 MW ceiling — 99 capped hours, the tile reading CAPPED, and the log marking hour 250 and hour 350. The page shows no counterfactual, so build one: the run finishes at 142.1 B tokens, and the same run with the facility budget raised to 1.05 MW finishes at 142.8 B with nothing capped. The warm spell cost about 0.7 B tokens, and 1.05 MW is the headroom that would have made it free.",
      "novice": "No. The model slows the GPUs down until the building sits exactly on its 0.95 MW limit — 99 hours of it, with the tile reading CAPPED and the log marking hour 250 and hour 350. The page never shows what would have happened otherwise, so try it: the run ends at 142.1 billion, and the same run with the budget raised to 1.05 MW ends at 142.8 billion with nothing held back. The warm spell cost about 0.7 billion, and 1.05 MW would have made it free."
     },
     "cite": [
      "PhysicsAIFactory/backend/tests/test_engine.py::test_facility_never_exceeds_budget",
      "PhysicsAIFactory/backend/tests/test_engine.py::test_warm_day_sheds_load_and_logs_it"
     ]
    },
    {
     "q": {
      "standard": "Where does the dice roll for GPU failures happen, and in which run can you actually watch work being lost?",
      "novice": "Where does the model roll dice to decide when a GPU breaks, and in which run can you see the lost work?"
     },
     "a": {
      "standard": "Nowhere: failures arrive on MTBF arithmetic — 50,000 hours per GPU over 576 GPUs, so one about every 87 hours, landing at hours 199, 286, 373 and 460 of a 480-hour run and at the same hours every time. The engine is not allowed to import random. Lost work is only visible in Checkpoint Goldilocks, which saves every 480 minutes: its log reads 2.39 B tokens rolled back, then 1.99, 1.59, 1.19, 0.80 — shrinking by arithmetic rather than luck, because 87 hours is not a whole number of 8-hour saves and each failure lands an hour closer to its save. The starved-cluster run saves every 60 minutes, so its rollbacks are shorter than the engine's one-hour tick: the log says the loss rounds away and the token total never dips. Looking for a dip there and not finding one is the expected result, not a bug.",
      "novice": "Nowhere. Breakdowns are worked out by division, not chance: one GPU fails on average every 50,000 hours, there are 576 of them, so one breaks about every 87 hours — hours 199, 286, 373 and 460, the same in every run. You can only see work being thrown away in Checkpoint Goldilocks, which saves every eight hours: its log shows 2.39 billion lost, then 1.99, 1.59, 1.19, 0.80. In the starved-cluster run the saving happens every hour, and the model counts in whole hours, so the losses are too small to show and the total never dips. That is expected, not a fault."
     },
     "cite": [
      "PhysicsAIFactory/backend/tests/test_engine.py::test_failures_arrive_on_the_mtbf_schedule_and_roll_back_tokens",
      "PhysicsAIFactory/backend/tests/test_engine.py::test_rollback_log_agrees_with_the_token_counter"
     ]
    }
   ],
   "pins": [],
   "scenarioPins": [
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": 249,
     "field": "tokensPerS",
     "value": 33173,
     "tol": 5
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": 300,
     "field": "tokensPerS",
     "value": 11514,
     "tol": 5
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": 249,
     "field": "facilityMw",
     "value": 0.9,
     "tol": 0.01
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": 300,
     "field": "facilityMw",
     "value": 0.69,
     "tol": 0.01
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": 249,
     "field": "usdPerMtok",
     "value": 11.42,
     "tol": 0.02
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": 300,
     "field": "usdPerMtok",
     "value": 12.19,
     "tol": 0.02
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": -1,
     "field": "usdPerMtok",
     "value": 13.85,
     "tol": 0.02
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "starved-cluster",
     "step": 300,
     "field": "gpuIdleDataPct",
     "value": 65.3,
     "tol": 0.2
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "stand-up",
     "step": 112,
     "field": "costUsdM",
     "value": 0.078,
     "tol": 0.002
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "stand-up",
     "step": 111,
     "field": "tokensPerS",
     "value": 0,
     "tol": 0.01
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "checkpoint-goldilocks",
     "step": -1,
     "field": "tokensTotalB",
     "value": 182.7,
     "tol": 0.05
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "checkpoint-goldilocks",
     "step": -1,
     "field": "tokensTotalB",
     "value": 190.5,
     "tol": 0.05,
     "patch": {
      "config": {
       "resilience": {
        "checkpointIntervalMin": 60
       }
      }
     }
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "checkpoint-goldilocks",
     "step": -1,
     "field": "tokensTotalB",
     "value": 187.7,
     "tol": 0.05,
     "patch": {
      "config": {
       "resilience": {
        "checkpointIntervalMin": 5
       }
      }
     }
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "checkpoint-goldilocks",
     "step": -1,
     "field": "tokensTotalB",
     "value": 190.18,
     "tol": 0.05,
     "patch": {
      "config": {
       "resilience": {
        "checkpointIntervalMin": 29
       }
      }
     }
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "warm-day",
     "step": -1,
     "field": "tokensTotalB",
     "value": 142.13,
     "tol": 0.05
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "warm-day",
     "step": -1,
     "field": "tokensTotalB",
     "value": 142.84,
     "tol": 0.05,
     "patch": {
      "config": {
       "facility": {
        "mwBudget": 1.05
       }
      }
     }
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "warm-day",
     "step": 260,
     "field": "powerCapped",
     "value": true
    },
    {
     "twin": "PhysicsAIFactory",
     "scenario": "warm-day",
     "step": 260,
     "field": "facilityMw",
     "value": 0.95,
     "tol": 0.005
    },
    {
     "twin": "PhysicsCompute",
     "scenario": "starved",
     "step": 30,
     "field": "dcPowerW",
     "value": 7354,
     "tol": 5
    },
    {
     "twin": "PhysicsCompute",
     "scenario": "starved",
     "step": 250,
     "field": "dcPowerW",
     "value": 7624,
     "tol": 5
    },
    {
     "twin": "PhysicsCompute",
     "scenario": "starved",
     "step": 400,
     "field": "dcPowerW",
     "value": 5522,
     "tol": 5
    },
    {
     "twin": "PhysicsCompute",
     "scenario": "starved",
     "step": 250,
     "field": "tokensPerS",
     "value": 960,
     "tol": 1
    },
    {
     "twin": "PhysicsCompute",
     "scenario": "starved",
     "step": 400,
     "field": "tokensPerS",
     "value": 288,
     "tol": 1
    },
    {
     "twin": "PhysicsCompute",
     "scenario": "starved",
     "step": 250,
     "field": "fanPowerW",
     "value": 387,
     "tol": 3
    },
    {
     "twin": "PhysicsCompute",
     "scenario": "starved",
     "step": 400,
     "field": "fanPowerW",
     "value": 48,
     "tol": 3
    }
   ],
   "lab": {
    "twin": "PhysicsAIFactory",
    "port": 5219,
    "id": "feed-the-worst-day",
    "title": "Feed the cluster on its worst day",
    "difficulty": 1,
    "label": "Open the lab: Feed the cluster on its worst day",
    "goal": {
     "standard": "Sixteen racks behind a data platform sized to feed them exactly — until, mid-run, the platform loses half its throughput and keeps it. Size the platform so no GPU ever waits for data, deliver real work, and buy no more storage than that worst day needs. This is the capstone's hero counter as a purchasing decision.",
     "novice": "A large cluster is fed data by a storage platform that is exactly big enough — and then, part way through, half of it stops working and never comes back. Make sure the chips never sit waiting for data, keep real work coming out, and do not buy more storage than that bad day actually requires."
    },
    "lever": {
     "standard": "Headroom bought before the failure is the only headroom there is; idle-due-to-data is the metric that prices it.",
     "novice": "The only spare capacity you get is the capacity you bought in advance. Watch the gauge that says how much of the time the chips are idle waiting for data."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsAIFactory/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsAIFactory/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "couplings": {
    "twin": "compose",
    "port": 5221,
    "chain": "factory-fed",
    "ids": [
     "c1",
     "c2",
     "c3",
     "c4",
     "c8"
    ],
    "seams": [
     "c1",
     "c2",
     "c3",
     "c4"
    ],
    "cite": [
     "compose/tests/test_c8.py::test_fed_and_aggregate_agree_when_nothing_is_wrong",
     "compose/tests/test_determinism.py::test_every_preset_chain_is_deterministic_and_its_seams_hold"
    ],
    "text": {
     "standard": "Every module until now has carried one number across by hand: the rack's liquid watts into the CDU, the CDU's supply temperature and cap back into the rack, the storage platform's delivery into the GPUs' data feed, a gray link into lost tokens. The compose app makes that carry a piece of code with a test on it — one engine's trace becomes the next engine's scenario, and an identity is asserted across the seam. The chain that ends this course is the AI factory fed by real engines rather than by its own first-order aggregates: the capstone's headline instruments, computed from the same traces you have been reading all along.",
     "novice": "Until now you have carried a number from one model to the next in your head: the heat the rack makes becomes the heat the cooling unit has to remove, and so on. The compose app does that carrying in code, and checks each hand-off — nothing is lost or invented in between. The last chain runs the AI factory from the other models' own results instead of its own rough estimates, so the big dashboard is built out of the small models you already know."
    },
    "how": {
     "standard": "Open the chain, read the seam table, and check the identity column: each row is a coupling with a stated tolerance and a pytest case that holds it. Then open the same chain on its bad day and watch which instrument moves first — the coupled chain is the only place in the course where a cooling decision and a token count are the same computation.",
     "novice": "Open the chain and look at the table of hand-offs. Each row says what was passed, how closely the two sides agree, and which test checks it. Then run the bad-day version and watch which number moves first."
    }
   },
   "bridge": {
    "text": {
     "standard": "Reopen the Colossus page with the modules behind you. The dashboard draws six blocks, and the drawing maps five of them: compute is the XE9680 and XE9712 racks, fabric the SN6000 leaf/spine, data the Exascale tier, cooling the IR7000 loop, and power the reported ~150 MW grid feed with Tesla Megapack buffering during the build-out. The sixth, resilience, has no counterpart there: checkpoint intervals and failure rates are not something the public sources report, which is why two of the checks above had to be answered from the simulator instead. The page's note box separates what the sources state from what the drawing invents, and that habit is the last lesson.",
     "novice": "Now open the Colossus page again. You have played every model it links to. Five of the dashboard's six blocks are on that drawing: the compute racks, the network, the storage, the cooling, and the power feed (about 150 MW from the grid, with Tesla battery packs smoothing the build-out). The sixth, the saving-and-recovering part, is not there at all — nobody has published how often that cluster saves its work, which is why two of the questions above had to be answered inside the simulator. Notice how the page separates facts from drawings; keeping those apart is the last lesson."
    },
    "next": null,
    "also": [
     {
      "module": "N3",
      "text": {
       "standard": "Between these GPUs and their tokens sits a software layer the dashboard does not draw: partitioning, scheduling and serving, which the NVIDIA track teaches with MIG, Run:ai, Triton and NIM.",
       "novice": "Between the chips and the answers they produce there is software this dashboard does not show: sharing the chips out and serving the model. The NVIDIA track covers it."
      }
     }
    ]
   }
  },
  {
   "id": "E1",
   "title": "Rack power: the runtime the battery really has",
   "core": false,
   "idea": {
    "standard": "A UPS front panel's runtime is a calculation; a self-test is the only thing that checks it against the pack.",
    "novice": "The time-left number on a backup battery is a sum the unit works out. A real test is the only thing that checks that sum."
   },
   "prereqs": [],
   "background": {
    "standard": "A rack PDU is the strip a rack's kit plugs into, fed from one of the three phases of the building supply. A UPS is a battery between the utility and the rack; VRLA is the sealed lead-acid chemistry most rack UPSs use. A self-test is the UPS discharging its own pack on purpose to find out what it still holds.",
    "novice": "The machines in a rack plug into a power strip called a PDU. A building's electricity arrives on three separate supply lines, called phases, and each strip feeds from one of them. Between the wall and the rack sits a UPS: a battery that carries the rack when the power fails. Its battery is a sealed lead type that fades over the years. A self-test is the UPS running on that battery on purpose, to find out how much is left in it."
   },
   "objectives": [],
   "entries": [
    {
     "twin": "PhysicsRackPower",
     "port": 5217,
     "pageTitle": "Rack PDU &amp; UPS Physics Simulator",
     "name": "Rack PDU and UPS physics",
     "links": [
      {
       "kind": "scenario",
       "id": "old-batteries",
       "title": "The 4-year-old batteries",
       "label": "The 4-year-old batteries",
       "how": {
        "standard": "The utility fails a minute into a 15-minute run; use a faster speed. The UPS panel carries two runtime readouts side by side — read both, and the equation under them. The figures are the simulator's estimates.",
        "novice": "The power goes out one minute into the run, so press a faster speed. The battery panel shows two different time-left numbers next to each other; read both. The numbers are the simulator's estimates."
       }
      },
      {
       "kind": "scenario",
       "id": "self-test-truth",
       "title": "The self-test that told the truth",
       "label": "The self-test that told the truth"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "A four-year-old VRLA pack is on battery after a utility failure. Is the runtime on the front panel too high, too low, or right?",
     "novice": "The power goes out and an old backup battery takes over. Is the time-left number on its screen too high, too low, or right?"
    },
    "options": [
     "Too high",
     "Too low",
     "Right"
    ],
    "answer": 0,
    "reveal": {
     "standard": "Too high. The panel predicts from nameplate capacity; the faded pack delivers a fraction of it, and actual over predicted equals the capacity fraction.",
     "novice": "Too high. The screen assumes the battery is new. It is not, and it runs out early."
    },
    "cite": [
     "PhysicsRackPower/backend/tests/test_engine.py::test_old_batteries_runtime_gap_is_the_capacity_fraction"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "After four VRLA years, is the pack above or below 80% of nameplate?",
      "novice": "After four years, does the battery still hold more or less than 80% of what its label says?"
     },
     "a": {
      "standard": "Below. The twin's test requires the capacity fraction to be under 0.8, and the front panel's runtime is high by that same fraction.",
      "novice": "Less. The battery has faded to under 80% of its printed capacity, and the time-left number on the screen is too big by exactly that much."
     },
     "cite": [
      "PhysicsRackPower/backend/tests/test_engine.py::test_old_batteries_runtime_gap_is_the_capacity_fraction"
     ]
    },
    {
     "q": {
      "standard": "Moving loads between phases: does it change the total power?",
      "novice": "If you move some machines from one supply line to another, does the rack use more electricity in total?"
     },
     "a": {
      "standard": "No. It changes the imbalance between the three phases and relieves phase A; the PDU input watts are unchanged.",
      "novice": "No. The total is the same. What changes is how evenly the three supply lines share it, which is what takes the strain off the busiest one."
     },
     "cite": [
      "PhysicsRackPower/backend/tests/test_engine.py::test_balance_the_phases_moves_conserve_and_relieve"
     ]
    }
   ],
   "pins": [],
   "lab": {
    "twin": "PhysicsRackPower",
    "port": 5217,
    "id": "three-feeds-eight-servers",
    "title": "Three feeds, eight unequal servers",
    "difficulty": 1,
    "label": "Open the lab: Three feeds, eight unequal servers",
    "goal": {
     "standard": "Eight unequal servers share three phases. Dealt out in order, one phase sits well past the continuous-load line. Re-plug them so every phase stays inside the rule, then get the imbalance as low as it will go — moving a load changes which phase carries it, never the total.",
     "novice": "Eight servers of different sizes are plugged into three electrical circuits. Done in the obvious order, one circuit is loaded too heavily. Move the plugs around so no circuit is overloaded, and then make the three as even as you can. Moving a server never changes the total power — only which circuit carries it."
    },
    "lever": {
     "standard": "It is a bin-packing problem with three bins and a per-bin continuous-load ceiling; the imbalance objective breaks ties between packings that all pass.",
     "novice": "Think of three buckets that must not overflow. Several arrangements pass; the best one is the most even."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsRackPower/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsRackPower/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Return to the course home to pick another module.",
     "novice": "Go back to the course home to choose what to do next."
    },
    "next": null
   }
  },
  {
   "id": "E2",
   "title": "Shared chassis: the noisy neighbor",
   "core": false,
   "idea": {
    "standard": "One hot sled taxes the chassis fans for all eight bays.",
    "novice": "In a chassis where eight servers share the fans, one busy server makes the fans work harder for everyone."
   },
   "prereqs": [],
   "background": {
    "standard": "The MX7000 is a 7U chassis with eight bays. A sled is a server that slides into one bay; the nine fans and the pooled power supplies (PSUs) belong to the chassis, not to any sled. N+1 redundancy means one spare PSU. Grid redundancy splits the PSUs across two separate AC feeds from the building, so it also covers a whole feed failing.",
    "novice": "This is one large box with eight slots. Each slot holds a slide-in server, called a sled. The box's nine fans and its power supplies are shared: they belong to the box, not to any one server. There are two ways to arrange spare power supplies. One keeps a single spare, which covers a power supply dying. The other splits them across two separate cables from the building, which also covers one of those cables dying."
   },
   "objectives": [],
   "entries": [
    {
     "twin": "PhysicsMX7000",
     "port": 5212,
     "pageTitle": "MX7000 Shared-Infrastructure Simulator",
     "name": "MX7000 modular chassis physics",
     "links": [
      {
       "kind": "scenario",
       "id": "noisy-neighbor",
       "title": "The noisy neighbor, thermally",
       "label": "The noisy neighbor, thermally",
       "how": {
        "standard": "The busy sled only starts two minutes into the run, so use a faster speed to reach t=120 s. Read the per-sled power list and the fan line in Instruments before and after.",
        "novice": "Nothing happens for the first two minutes of the run, so press a faster speed. Then compare the list of eight servers' watts, and the fan line, before and after one of them gets busy."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "One sled runs at 100% and seven sit idle. Do the seven idle sleds draw more power than before?",
     "novice": "One of eight servers works hard and the rest do nothing. Do the idle ones start using more power?"
    },
    "options": [
     "Yes, a little each",
     "No, but the shared fan bill rises",
     "No, and nothing else changes"
    ],
    "answer": 1,
    "reveal": {
     "standard": "No. The seven draw what they drew before, within 2 W, but the shared fan wall spins up by more than 10 points and the fan power rises by more than 15 W for everyone.",
     "novice": "No, the idle servers are unchanged. But the shared fans spin up for the busy one, and everyone pays for that."
    },
    "cite": [
     "PhysicsMX7000/backend/tests/test_engine.py::test_noisy_neighbor_taxes_the_shared_fans"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Which slot does the fan controller target?",
      "novice": "The fans speed up for one of the eight servers. Which one?"
     },
     "a": {
      "standard": "The hottest one: slot 1, the noisy sled. The readout names it.",
      "novice": "The hottest one, which here is the busy server in slot 1. The fans follow whichever server is hottest, whatever the other seven are doing."
     },
     "cite": [
      "PhysicsMX7000/backend/tests/test_engine.py::test_noisy_neighbor_taxes_the_shared_fans"
     ]
    },
    {
     "q": {
      "standard": "With N+1 PSU redundancy, does the chassis survive losing a whole AC feed?",
      "novice": "With just one spare power supply, does the box keep running when a whole supply cable from the building fails?"
     },
     "a": {
      "standard": "No. N+1 covers one supply dying, not a feed dying, which takes down every PSU on that feed at once. Grid redundancy rides through the same event, because the surviving feed still carries half the supplies.",
      "novice": "No. One spare covers one power supply failing. A whole cable failing takes out several supplies at the same time. The other arrangement, split across two cables, survives it."
     },
     "cite": [
      "PhysicsMX7000/backend/tests/test_engine.py::test_nplus1_does_not_survive_a_feed_loss",
      "PhysicsMX7000/backend/tests/test_engine.py::test_grid_redundancy_survives_a_whole_feed_loss"
     ]
    }
   ],
   "pins": [],
   "lab": {
    "twin": "PhysicsMX7000",
    "port": 5212,
    "id": "spread-the-heat",
    "title": "Spread the heat",
    "difficulty": 1,
    "label": "Open the lab: Spread the heat",
    "goal": {
     "standard": "Four sleds flat out and four idle is tidy, and the shared fan wall pays for it. Deliver the same work with the chassis fans averaging far less, then get mean wall power down. The fan controller tracks the hottest sled, so concentration is the thing being priced.",
     "novice": "Half the blades work hard and half do nothing. That looks neat, but the fans — which are shared by everything — run fast because of the hottest blade. Do the same amount of work with the fans running much slower, and use less electricity at the wall."
    },
    "lever": {
     "standard": "Spread the same total load over more sleds: the hottest-sled target falls, and fan power goes with speed cubed.",
     "novice": "Share the work out over all the blades. No blade gets as hot, so the fans can run slower — and slower fans cost much less."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsMX7000/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsMX7000/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Return to the course home to pick another module.",
     "novice": "Go back to the course home to choose what to do next."
    },
    "next": null
   }
  },
  {
   "id": "E3",
   "title": "Rugged edge: the filter nobody changed",
   "core": false,
   "idea": {
    "standard": "A fouled filter turns a heat wave the server could survive into one it throttles through.",
    "novice": "A dusty air filter can be the difference between a server coping with a hot day and a server slowing down."
   },
   "prereqs": [],
   "background": {
    "standard": "The XR servers are short, rugged PowerEdges built to live outside a data hall, with a dust filter ahead of the drives. Airflow is measured in CFM (cubic feet per minute); throttling is the server slowing its processors and accelerators to stay under a temperature limit. The build in this run carries accelerators — add-in cards at 75 W each — and the instruments report the work they lose while throttled.",
    "novice": "These servers are built to sit outside a proper computer room, bolted to a factory wall or a cabinet at a phone mast, so their air comes in through a dust filter. Airflow is measured in CFM. Throttling means the server deliberately slows itself down to keep its temperature safe. The machine in this run also carries add-in cards for extra number-crunching, called accelerators, and the screen shows how much of their work is lost when it slows down."
   },
   "objectives": [],
   "entries": [
    {
     "twin": "PhysicsXR",
     "port": 5213,
     "pageTitle": "PowerEdge XR Rugged-Edge Physics Simulator",
     "name": "PowerEdge XR rugged edge physics",
     "links": [
      {
       "kind": "scenario",
       "id": "filter-nobody-changed",
       "title": "The filter nobody changed",
       "label": "The filter nobody changed",
       "how": {
        "standard": "Use a faster speed to get through the heat wave. Below the map, Months since filter service sets the filter's state at t=0, and the Change the filter now button cleans it mid-run — that button is what the second question below asks about. To run the clean-filter comparison instead, set the slider to 0 and press Restart run.",
        "novice": "Press a faster speed to get through the hot day. Under the picture, a slider sets how long the filter has gone unserviced, and a button called Change the filter now cleans it while the run is playing — that button is what the second question asks about. To compare against a clean filter from the start, set the slider to 0 and press Restart run."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "Same build, same heat wave. One filter has six months of heavy dust, the other is new. Which one throttles?",
     "novice": "Two identical servers on a very hot day. One has a clogged dust filter, one has a clean filter. Which one slows down?"
    },
    "options": [
     "Both",
     "Only the fouled one",
     "Neither"
    ],
    "answer": 1,
    "reveal": {
     "standard": "Only the fouled one. The clean filter rides out the same day with zero throttle seconds, and the fouled filter visibly costs airflow for the same fan wall.",
     "novice": "Only the dusty one. Clean air filters let enough air through; the clogged one does not."
    },
    "cite": [
     "PhysicsXR/backend/tests/test_engine.py::test_fouled_filter_throttles_where_a_clean_one_survives"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "At constant work, what does fouling cost?",
      "novice": "If the server keeps doing the same work, what does a dusty filter cost?"
     },
     "a": {
      "standard": "Fan power. The fans spin faster to push the same air through a dirtier filter, while CPU power is unchanged.",
      "novice": "Electricity for the fans. They have to work harder to pull the same amount of air through the dirty filter. The processor's own power does not change at all."
     },
     "cite": [
      "PhysicsXR/backend/tests/test_engine.py::test_fouling_costs_fan_power_at_constant_work"
     ]
    },
    {
     "q": {
      "standard": "What happens right after a clean-filter event — the Change the filter now button, pressed mid-run?",
      "novice": "What happens right after you press Change the filter now in the middle of a run?"
     },
     "a": {
      "standard": "Fouling drops to 0 and the fans relax: the same rpm now moves more air, so the controller backs the fan wall down.",
      "novice": "The filter is clean again, so the same fan speed moves more air, and the fans slow down straight away."
     },
     "cite": [
      "PhysicsXR/backend/tests/test_engine.py::test_clean_filter_event_restores_airflow"
     ]
    }
   ],
   "pins": [],
   "lab": {
    "twin": "PhysicsXR",
    "port": 5213,
    "id": "dust-and-heat",
    "title": "Six months of dust, one hot afternoon",
    "difficulty": 1,
    "label": "Open the lab: Six months of dust, one hot afternoon",
    "goal": {
     "standard": "A fouled filter, a hot afternoon, and nobody able to reach the site. Deliver the work for the whole run without a second of throttling. The lesson is where the throttle lands: the accelerators are in their own air lane, so turning the CPU down buys nothing.",
     "novice": "The air filter has not been changed for months, the afternoon is hot, and nobody can visit. Keep the work going for the whole run without the machine ever slowing itself down. The trick is knowing which part is actually overheating."
    },
    "lever": {
     "standard": "Fouling is an airflow-resistance penalty: the same rpm moves less air, and the controller buys it back at the cubic price. Ease the dial on the lane that is actually hot.",
     "novice": "A dirty filter means the fans move less air at the same speed. Find which part is too hot and ease off that one, not the others."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsXR/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsXR/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Return to the course home to pick another module.",
     "novice": "Go back to the course home to choose what to do next."
    },
    "next": null
   }
  },
  {
   "id": "E4",
   "title": "Dedupe as arithmetic: the entropy alarm",
   "core": false,
   "idea": {
    "standard": "The entropy of today's changed data raises the alarm within days; capacity notices weeks later.",
    "novice": "Encrypted data looks like random noise. Watching for that noise in each day's backup catches ransomware long before the disks fill up."
   },
   "prereqs": [],
   "background": {
    "standard": "A backup appliance stores each day's backup once, by recognising the pieces it already holds — deduplication. Entropy here means how random the day's changed data looks, and encrypted data looks random. The dedupe ratio is logical data over physical data stored: an outcome, never a setting.",
    "novice": "A backup machine saves space by noticing which parts of today's backup it already has, and keeping only what is new. That is called deduplication. Encryption scrambles data so it looks like random noise, and the simulator measures how random-looking each day's new data is. The ratio on screen is how much data the customer thinks is stored, divided by how much disk it really takes."
   },
   "objectives": [],
   "entries": [
    {
     "twin": "PhysicsDataDomain",
     "port": 5215,
     "pageTitle": "Data Domain Dedupe Physics",
     "name": "Data Domain dedupe physics",
     "links": [
      {
       "kind": "scenario",
       "id": "entropy-alarm",
       "title": "Entropy as a smoke alarm",
       "label": "Entropy as a smoke alarm",
       "lockedLabel": "The run where ransomware starts on day 40",
       "how": {
        "standard": "The run is 90 days at a day a tick; use a faster speed. Watch two readouts as day 40 passes: the entropy of the day's changed data, and the capacity curve. The figures are the simulator's estimates.",
        "novice": "The run covers 90 days, so press a faster speed. As day 40 goes by, watch two things: how random the new data looks, and how fast the disks are filling. The numbers are the simulator's estimates."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "Ransomware starts on day 40. Which notices first: the entropy of the changed data, or the capacity curve?",
     "novice": "An attack starts on day 40. Which spots it first: checking how random each day's new data looks, or watching the disks fill?"
    },
    "options": [
     {
      "standard": "Entropy, within days",
      "novice": "The randomness check, within days"
     },
     {
      "standard": "Capacity, within days",
      "novice": "The disks filling up, within days"
     },
     "Both on the same day"
    ],
    "answer": 0,
    "reveal": {
     "standard": "Entropy. The alarm fires between day 40 and day 42; the capacity curve leaves its trend weeks later.",
     "novice": "The randomness check, within two days. The disk graph takes weeks to look wrong."
    },
    "cite": [
     "PhysicsDataDomain/backend/tests/test_engine.py::test_acceptance_entropy_alarm_fires_before_capacity_notices"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Data that is already high-entropy but static: does it dedupe?",
      "novice": "Data that already looks random but never changes — does the machine still save space on it?"
     },
     "a": {
      "standard": "Yes. The same pieces arrive every day, so they are stored once; what random-looking data will not do is compress.",
      "novice": "Yes. The same pieces come back every day, so it only keeps them once. What it cannot do is squeeze them any smaller."
     },
     "cite": [
      "PhysicsDataDomain/backend/tests/test_engine.py::test_static_high_entropy_still_dedupes_but_does_not_compress"
     ]
    },
    {
     "q": {
      "standard": "Is the dedupe ratio a setting?",
      "novice": "Can you set the space-saving ratio?"
     },
     "a": {
      "standard": "No. It is the quotient of logical over physical, and physical is a ledger that must balance every day: yesterday's total, plus what was new, minus what expired.",
      "novice": "No. It is the result of a sum, not a dial. The disk used today is yesterday's disk, plus whatever was new, minus whatever aged out."
     },
     "cite": [
      "PhysicsDataDomain/backend/tests/test_engine.py::test_capacity_conservation_every_day"
     ]
    }
   ],
   "pins": [],
   "lab": {
    "twin": "PhysicsDataDomain",
    "port": 5215,
    "id": "branch-box-memory",
    "title": "How long can the branch box remember?",
    "difficulty": 1,
    "label": "Open the lab: How long can the branch box remember?",
    "goal": {
     "standard": "Retention is the ratio's engine, so turn it up — on the entry appliance, protecting a dataset with a modest daily change rate. Get the highest dedupe ratio you can while the store stays under its fill line and no night's ingest takes longer than 4 hours.",
     "novice": "The longer you keep backups, the better deduplication looks, because each new backup is mostly a copy of yesterday's. So keep as much history as you can, without filling the appliance up, and without any night's backup taking the appliance longer than 4 hours to take in."
    },
    "lever": {
     "standard": "Physical growth per generation is the novel fraction, so retention buys ratio linearly until either the capacity line or the nightly ingest time binds. Find which binds first.",
     "novice": "Each extra day of history costs only the part that changed. Push it until either the disk runs out or a night's backup takes too long, then stop just before."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsDataDomain/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsDataDomain/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Return to the course home to pick another module.",
     "novice": "Go back to the course home to choose what to do next."
    },
    "next": null
   }
  },
  {
   "id": "E5",
   "title": "Modernize without migrating",
   "core": false,
   "idea": {
    "standard": "A new generation joins a live cluster with zero downtime; the 3× only arrives once every volume has moved.",
    "novice": "New storage hardware joins the old while everything keeps running, and the speed-up only shows once everything has moved over."
   },
   "prereqs": [],
   "background": {
    "standard": "The trace is a new-generation appliance joining a live cluster beside the previous one. IOPS is I/O operations per second, the storage speed counter. The rebalance is the cluster moving volumes onto the new appliance one at a time while hosts keep reading and writing; each volume's hosts switch paths as it arrives. Once all have moved, the cutover step lifts the workload limit the trace held during the move. Effective capacity is what the cluster offers after data reduction.",
    "novice": "A new storage box joins the old one while everything keeps running. The speed counter is in IOPS: reads and writes per second. First the cluster moves the stored volumes across one at a time, which is called the rebalance; the computers switch to the new box for each volume as it arrives. When all have moved, the story lets the amount of work go up. The simulator calls that step the cutover. Capacity is quoted as effective capacity, meaning after the array has squeezed the data down."
   },
   "objectives": [],
   "entries": [
    {
     "twin": "DellPowerStoreElite",
     "port": 5220,
     "pageTitle": "PowerStore Elite Inside",
     "trace": "join",
     "name": "PowerStore Elite cluster join",
     "links": [
      {
       "kind": "tour",
       "id": "zero-downtime-join",
       "label": "Guided tour, at the zero-downtime join",
       "lockedLabel": "Guided tour, at the join"
      },
      {
       "kind": "phase",
       "value": "rebalance",
       "label": "Join trace, at the live rebalance"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "During the longest stage of the join, the live rebalance, how many seconds of downtime do hosts see?",
     "novice": "While the new hardware takes over the data, how long are the applications cut off?"
    },
    "options": [
     "None",
     {
      "standard": "A few seconds per volume",
      "novice": "A few seconds, each time a piece of data moves"
     },
     {
      "standard": "Minutes, during cutover",
      "novice": "Minutes, while the new box takes over"
     }
    ],
    "answer": 0,
    "reveal": {
     "standard": "None, on every step: the downtime counter reads 0 s throughout. The rebalance may tax service, never stop it — the IOPS counter rises from 250K to 300K as volumes move, and the twin's test pins it above 85% of baseline. The figures are illustrative.",
     "novice": "Not at all: the downtime counter stays at 0 seconds. Nothing stops during the move, and the speed counter creeps up from 250K to 300K. The numbers are illustrative."
    },
    "cite": [
     "DellPowerStoreElite/backend/tests/test_engine.py::test_downtime_is_always_zero",
     "DellPowerStoreElite/backend/tests/test_engine.py::test_service_never_pauses"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "When does the cluster serve at least 3× its baseline?",
      "novice": "When does the storage actually get about three times faster?"
     },
     "a": {
      "standard": "Only from the cutover step, after every volume has moved: the IOPS counter goes from 250K to 300K during the move, at or below 1.2× baseline, and reads 760K at cutover. The tripling is Dell's claim for this appliance; the twin's figures are illustrative.",
      "novice": "Only once everything has moved. The speed counter goes from 250K to 300K during the move, then reads 760K at the cutover step. Tripling the speed is Dell's own claim for this product, and the simulator's numbers are illustrative."
     },
     "cite": [
      "DellPowerStoreElite/backend/tests/test_engine.py::test_performance_triples_only_after_cutover"
     ]
    },
    {
     "q": {
      "standard": "When does effective capacity jump?",
      "novice": "When does the amount of space the cluster offers go up?"
     },
     "a": {
      "standard": "Exactly once, at the join: the panel reads 1.2 PB before it and 7.0 PB after, and never moves again. Dell's effective-capacity figures assume its data-reduction guarantee; the twin's numbers are illustrative.",
      "novice": "Once, the moment the new box joins: the panel goes from 1.2 PB to 7.0 PB and then stays there. Those capacity figures assume Dell's promise about how far it can squeeze data, and the simulator's numbers are illustrative."
     },
     "cite": [
      "DellPowerStoreElite/backend/tests/test_engine.py::test_effective_capacity_only_grows_and_jumps_at_the_join"
     ]
    }
   ],
   "pins": [],
   "bridge": {
    "text": {
     "standard": "Return to the course home to pick another module.",
     "novice": "Go back to the course home to choose what to do next."
    },
    "next": null
   }
  },
  {
   "id": "E6",
   "title": "The laptop's power path",
   "core": false,
   "idea": {
    "standard": "An unrecognized adapter throttles the laptop, but the power-up sequence still completes.",
    "novice": "If the laptop doesn't recognize its charger, it slows itself down and stops charging, but it still starts up."
   },
   "prereqs": [],
   "background": {
    "standard": "The adapter and the laptop exchange an identity signal down a third conductor in the barrel plug — Dell calls it the PSID, the power supply ID. If the laptop cannot read it, it does not know how many watts are safe to draw, so it caps the CPU and GPU and refuses to charge. Steady state is the end of the trace, where the load has settled.",
    "novice": "The charger and the laptop talk to each other through an extra wire in the plug, so the laptop knows how powerful the charger is. If it cannot read that, it has no idea how much power it is safe to take, so it limits its processor and graphics chip and will not charge the battery. The end of the run, where everything has settled, is called steady state."
   },
   "objectives": [],
   "entries": [
    {
     "twin": "DellAlienware",
     "port": 5176,
     "pageTitle": "Alienware m18 Digital Twin",
     "name": "Alienware power path",
     "links": [
      {
       "kind": "tour",
       "id": "psid-handshake",
       "label": "Guided tour, at the charger handshake"
      },
      {
       "kind": "phase",
       "value": "handshake",
       "label": "Power trace, at the handshake"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "The adapter fails the 1-Wire PSID handshake. Does the laptop still reach steady state?",
     "novice": "The laptop can't confirm its charger is genuine. Does it still finish starting up?"
    },
    "options": [
     {
      "standard": "Yes, throttled and not charging",
      "novice": "Yes, but slowed down, and it will not charge"
     },
     {
      "standard": "No, it refuses to boot",
      "novice": "No, it refuses to start at all"
     },
     "Yes, at full speed"
    ],
    "answer": 0,
    "reveal": {
     "standard": "Yes. On the last step the instruments read CPU 15 W, GPU 10 W, system 50 W, charge 0 W, regime \"throttled (adapter not recognized)\" — the phase machine still ends at steady. The twin's test pins the same run: charging off throughout and CPU plus GPU never above 40 W. Figures are illustrative.",
     "novice": "Yes. At the end the screen reads 15 W for the processor and 10 W for the graphics — a fraction of what they can draw — charging 0 W, and a note that the charger was not recognised. It won't charge and it runs slowly, but it still starts up. The figures are illustrative."
    },
    "cite": [
     "DellAlienware/backend/tests/test_engine.py::test_unrecognized_adapter_is_throttled"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Does the battery level rise with an unrecognized adapter?",
      "novice": "With a charger the laptop cannot identify, does the battery fill up?"
     },
     "a": {
      "standard": "No. Charge power is 0 in every phase, so the battery counter ends exactly where it started.",
      "novice": "No. Charging is switched off the whole way through, so the battery percentage never moves from where it began."
     },
     "cite": [
      "DellAlienware/backend/tests/test_engine.py::test_unrecognized_adapter_is_throttled"
     ]
    },
    {
     "q": {
      "standard": "Starting deeply discharged, in what order does charging go?",
      "novice": "Starting from nearly empty, what order do the charging stages come in?"
     },
     "a": {
      "standard": "Precharge, then constant current, then constant voltage.",
      "novice": "First a gentle trickle to wake the cells, called precharge. Then the fast part, at a steady current. Then a slow finish, at a steady voltage."
     },
     "cite": [
      "DellAlienware/backend/tests/test_engine.py::test_charge_ramp_stages_in_order"
     ]
    }
   ],
   "pins": [],
   "lab": {
    "twin": "DellAlienware",
    "port": 5176,
    "id": "fit-the-brick",
    "title": "Fit the game inside the brick",
    "difficulty": 1,
    "label": "Open the lab: Fit the game inside the brick",
    "goal": {
     "standard": "At full tilt the machine asks for more than the adapter can give, and the pack drains while plugged in. Find the fastest setup that stays inside the adapter with the pack still charging at steady state — the hybrid-power column of this module's energy identity, closed.",
     "novice": "Playing at the highest setting asks the laptop for more power than the charger can supply, so the battery quietly drains even though it is plugged in. Find the fastest settings that the charger can actually keep up with, with the battery still filling."
    },
    "lever": {
     "standard": "Thermal mode and the load dials set demand; the adapter rating is the ceiling; whatever is left after the system is what charges.",
     "novice": "Turn the performance mode down step by step until the charger can cover the machine and still have something left for the battery."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "DellAlienware/backend/tests/test_labs.py::test_lab_invariants",
     "DellAlienware/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Return to the course home to pick another module.",
     "novice": "Go back to the course home to choose what to do next."
    },
    "next": null
   },
   "failures": [
    {
     "twin": "DellAlienware",
     "port": 5176,
     "name": "Alienware: plugged in, not charging",
     "scenario": "charge-taper-diagnostics",
     "at": {
      "kind": "phase",
      "value": "heat"
     },
     "request": {
      "method": "POST",
      "endpoint": "simulate",
      "body": {
       "scenario": {
        "profileId": "m18-r2",
        "adapterId": "barrel-280",
        "startBatteryPct": 20,
        "thermalMode": "balanced",
        "workload": "gaming"
       }
      }
     },
     "label": "Charging-diagnostics trace, paused on the hot pack",
     "lockedLabel": "Charging-diagnostics trace, paused where it says Not charging",
     "q": {
      "standard": "The game has just been closed. The laptop is on its genuine 280 W adapter, the BIOS AC Adapter line reads 280 W, the system draws about 60 W, and the battery sits at 89%, but the status says Not charging. Is the adapter at fault, and what will make charging start again?",
      "novice": "You have just stopped playing a game. The laptop is plugged into its proper charger, the battery is at 89%, and it says Not charging. Is the charger broken? What will get it charging again?"
     },
     "options": [
      {
       "standard": "The adapter failed its handshake; replace it",
       "novice": "The charger could not identify itself; replace the charger"
      },
      {
       "standard": "The pack is too hot; airflow and time, then it resumes unprompted",
       "novice": "The battery is too hot; give it air and time, and it starts again on its own"
      },
      {
       "standard": "The 80% charge cap is active; change the BIOS charge mode",
       "novice": "A setting is holding it at 80%; change that setting"
      }
     ],
     "answer": 1,
     "a": {
      "standard": "The adapter is fine: the BIOS line reads its full wattage and about 220 W of headroom is unused. The pack is over its charge-temperature limit (46.5 °C here), so the charger holds charge power at zero to protect cycle life. The 45 °C trip is illustrative: it is the cell-level lithium-ion charge window, and Dell does not publish the firmware threshold. The status line reads the same Not charging it showed at the 80% cap; the pack temperature tells the cases apart. Replugging does nothing. The next state shows the pack back under the trip at 43.8 °C and still not charging, because the charger re-arms with hysteresis at an illustrative 42 °C. Charging then resumes unprompted and rejoins the taper at a lower wattage than before the pause. The only state in the walk that needs a part is the later swap phase, where the AC Adapter line reads Unknown.",
      "novice": "The charger is fine; the laptop recognises it at its full 280 W. The battery is simply too hot to charge safely after the game, so the laptop waits. The message looks the same as when charging stops at an 80% limit; the battery temperature is what tells you which case you are in. Unplugging and replugging does nothing. Let it cool with some airflow and it starts charging again by itself, a little after it drops below the limit, and more slowly than before because the battery is nearly full. The temperature figures are illustrative; Dell does not publish the exact ones."
     },
     "cite": [
      "DellAlienware/backend/tests/test_diagnostics.py::test_the_heat_pause_is_not_a_budget_problem",
      "DellAlienware/backend/tests/test_diagnostics.py::test_no_charge_while_the_pack_is_over_its_temperature_limit",
      "DellAlienware/backend/tests/test_diagnostics.py::test_charge_resumes_unprompted_only_after_the_pack_cools",
      "DellAlienware/backend/tests/test_diagnostics.py::test_the_thermal_inhibit_holds_until_the_resume_temperature",
      "DellAlienware/backend/tests/test_diagnostics.py::test_the_status_line_does_not_name_the_cause"
     ],
     "pins": [
      {
       "step": 12,
       "field": "packTempC",
       "value": 46.5
      },
      {
       "step": 12,
       "field": "chargeW",
       "value": 0.0
      },
      {
       "step": 12,
       "field": "systemW",
       "value": 60.0
      },
      {
       "step": 12,
       "field": "adapterReadout",
       "value": "280 W"
      },
      {
       "step": 13,
       "field": "packTempC",
       "value": 43.8
      },
      {
       "step": 13,
       "field": "chargeW",
       "value": 0.0
      },
      {
       "step": 16,
       "field": "adapterReadout",
       "value": "Unknown"
      }
     ]
    }
   ]
  },
  {
   "id": "E7",
   "title": "The data pipeline: the bottleneck moves",
   "core": false,
   "idea": {
    "standard": "Throughput is the minimum of the stages, so fixing one stage moves the bottleneck somewhere else.",
    "novice": "A pipeline runs only as fast as its slowest step. Speed up that step and a different step becomes the slowest."
   },
   "prereqs": [],
   "background": {
    "standard": "The pipeline is a chain of stages: data arrives, is cleaned, is indexed, and is served to the GPUs. Throughput is the minimum of the stages' rates, so one stage is the constraint and the rest carry slack. Backlog is the queue in front of the constraint, and the GPU idle due to data gauge is the share of GPU time spent waiting for data to show up.",
    "novice": "Data goes through a chain of steps: it arrives, it is cleaned up, it is filed, and then it is handed to the expensive computers. The chain moves only as fast as its slowest step, so work piles up in front of that step. One gauge on screen shows how much of the expensive computers' time is spent waiting for data."
   },
   "objectives": [],
   "entries": [
    {
     "twin": "PhysicsData",
     "port": 5210,
     "pageTitle": "Data &amp; Observability &middot; Pipeline Simulator",
     "name": "Data pipeline physics",
     "links": [
      {
       "kind": "scenario",
       "id": "find-the-bottleneck",
       "title": "Find the bottleneck",
       "label": "Find the bottleneck",
       "how": {
        "standard": "The run is 360 hours at an hour a tick and turns GPU processing on for you at hour 120, so use a faster speed. Watch the \"limited by\" readout: process, then index while the backlog drains, then arrival. The GPUs are served the pipeline's throughput plus about 5 TB/h of re-reads, which is why the idle gauge reads 0 while the backlog is draining. Rates are illustrative.",
        "novice": "The run covers 360 hours, an hour per tick, and at hour 120 it speeds up the cleaning step for you — press a faster speed to get there. Watch the line that says what is holding the pipeline back: first the cleaning step, then the next one, and at the end the data simply arriving. The rates are illustrative."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "Processing is the bottleneck. Turn on GPU processing. Where is the bottleneck now?",
     "novice": "The slowest step is processing. You make processing much faster. What is the slowest step now?"
    },
    "options": [
     "Still processing",
     "Somewhere else",
     "Nowhere; the pipeline is balanced"
    ],
    "answer": 1,
    "reveal": {
     "standard": "Somewhere else. The constraint relocates and throughput does not fall.",
     "novice": "A different step. Fixing one slow part just shows you the next one."
    },
    "cite": [
     "PhysicsData/backend/tests/test_engine.py::test_fixing_the_bottleneck_moves_it"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "If arrival stays above the constraint, what grows?",
      "novice": "If data keeps arriving faster than the slowest step can handle, what grows?"
     },
     "a": {
      "standard": "The backlog at the constraint, and the freshness lag with it: days-old data being served, and no error message anywhere.",
      "novice": "The queue in front of that step, and how old the data being served is. Nothing shows an error; the answers just quietly get staler."
     },
     "cite": [
      "PhysicsData/backend/tests/test_engine.py::test_backlog_and_freshness_grow_when_arrival_exceeds_the_constraint"
     ]
    },
    {
     "q": {
      "standard": "What does a serving shortfall show up as?",
      "novice": "If the chain cannot feed the expensive computers as fast as they want, where do you see that?"
     },
     "a": {
      "standard": "As the GPU idle due to data gauge: it opens near 31% in this run, and the twin's test pins a shortfall above 20%. Rates are illustrative.",
      "novice": "On the gauge for the expensive computers waiting: it opens near 31% in this run, then falls once the slow step is fixed. The rates are illustrative."
     },
     "cite": [
      "PhysicsData/backend/tests/test_engine.py::test_gpu_idle_reflects_serving_shortfall"
     ]
    }
   ],
   "pins": [],
   "lab": {
    "twin": "PhysicsData",
    "port": 5210,
    "id": "quiet-and-quick",
    "title": "A detector that is quiet and quick",
    "difficulty": 1,
    "label": "Open the lab: A detector that is quiet and quick",
    "goal": {
     "standard": "Issues are planted at known hours. Tune the detector so most of its flags are real, every planted issue is found, and mean time to detect stays inside the budget — then make detection as fast as the precision floor allows. Grading is against planted ground truth, not against the detector's own opinion.",
     "novice": "Problems have been hidden in the data at times the app knows. Tune the alarm so that most alarms are genuine, none of the hidden problems is missed, and the alarms arrive quickly. Then make it as quick as it can be without becoming noisy."
    },
    "lever": {
     "standard": "Sensitivity trades precision against detection latency along one curve; the recall floor forbids the quiet end and the precision floor forbids the loud end.",
     "novice": "One dial makes the alarm more eager: it finds things sooner but cries wolf more often. The rules block both extremes, so find the middle."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab, read its goal and constraints, and build the scenario with the controls this module already used. Run and grade replays the same pure engine and scores the trace: every constraint is measured from the trace, not taken on trust, so an idle build cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Set the controls the way you think will work, then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "PhysicsData/backend/tests/test_labs.py::test_lab_invariants",
     "PhysicsData/backend/tests/test_labs.py::test_there_are_three_labs_of_rising_difficulty"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Return to the course home to pick another module.",
     "novice": "Go back to the course home to choose what to do next."
    },
    "next": null
   }
  },
  {
   "id": "N1",
   "title": "One plug, one limit",
   "core": false,
   "idea": {
    "standard": "A graphics card takes almost all of its power through one connector, and that connector states its own limit before any load flows. What the card checks against that limit, and what it leaves unchecked, are two different things.",
    "novice": "A big graphics card gets nearly all its electricity through one plug. The plug tells the card how much it may take before the card takes any. This module is about what the card then checks, and what it does not."
   },
   "prereqs": [],
   "background": {
    "standard": "The card is a GeForce RTX 5090, which NVIDIA rates at 575 W. It has two feeds: the motherboard slot, good for 75 W, and one 16-pin connector (the 12V-2x6) rated for 600 W. Twelve of the sixteen pins carry power: six at 12 V and six returns. The other four are signal pins, and two of those are sense pins: how they are tied in the supply or the plug is a code for the most the cable may carry. A shunt is a small resistor a board uses to measure current. Every wattage on a step other than the 575 W and the 600 W is the twin's illustration.",
    "novice": "The card here is a GeForce RTX 5090, NVIDIA's largest gaming card, which can use 575 watts (W) — about as much as a small microwave. Power reaches it two ways: a little through the slot it sits in, and the rest through one plug with sixteen pins. Six of those pins bring the power in at 12 volts. Two smaller ones are sense pins: they carry no power, only a code that says how much the cable is allowed to deliver. Current is measured in amps (A). Apart from the 575 W and the plug's 600 W limit, the wattages you will see are made-up examples."
   },
   "objectives": [
    {
     "standard": "Say what the sense pins state, and when the card reads them relative to its first draw through the connector.",
     "novice": "Say what the two sense pins tell the card, and whether it finds out before or after it starts taking power."
    },
    {
     "standard": "Separate the total the card holds under the limit from the per-pin sharing nothing on the card measures.",
     "novice": "Tell apart the total the card keeps in check from the thing it never looks at: how evenly the six pins share."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaGeForceRTX5090",
     "port": 5267,
     "pageTitle": "NVIDIA GeForce RTX 5090 Inside",
     "trace": "power",
     "name": {
      "standard": "GeForce RTX 5090 power path",
      "novice": "GeForce RTX 5090: how the card is fed"
     },
     "links": [
      {
       "kind": "tour",
       "id": "sense-pins-set-the-limit",
       "label": "Guided tour, where the sense pins set the limit",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "tour",
       "id": "six-pins-one-measurement",
       "label": "Guided tour, at six pins and one measurement",
       "lockedLabel": "Guided tour, at the six power pins"
      },
      {
       "kind": "phase",
       "value": "sustained",
       "label": "Power trace, three hours into the load",
       "how": {
        "standard": "The link counts steps from zero; the twin's own panel counts from one, and so do the answers below.",
        "novice": "The model counts its steps from one, and the answers below use the numbers on its screen."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "A game holds the card at full power for three hours. About 47 A crosses the connector's six 12 V pins the whole time. How many of those six pins does the card measure one by one?",
     "novice": "A game runs the card flat out for three hours. All that time, electricity flows in through six power pins. How many of the six does the card measure separately?"
    },
    "options": [
     "All six",
     {
      "standard": "Three pairs, balanced against each other",
      "novice": "Three pairs of pins, compared with each other"
     },
     {
      "standard": "None: it measures only the sum",
      "novice": "None: it only measures the total"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "None. The pins-monitored-individually counter reads 0 on every step. What the card holds is the total: 563 W on the connector at full power against the 600 W the sense pins stated, 37 W of headroom and 0 W of sustained draw above the limit. That is 46.92 A, and an even share is 7.82 A a pin against a 9.2 A rating, a margin of 1.18 — but evenness is assumed, not measured. The sources: 575 W is NVIDIA's figure, the 600 W code and the 9.2 A rating are from Intel's ATX 3.1 design guide, and the single shunt after the six pins join is heise's report of a published board analysis of the Founders Edition; other makers' cards differ. The split of the watts is the twin's illustration.",
     "novice": "None of them. The counter for pins measured one by one reads 0 the whole way through. The card does watch the total: 563 W through the plug at full power, when the plug's limit is 600 W, so 37 W to spare. Shared evenly, each pin carries 7.82 A and is rated for 9.2 A, which is not much room — and the card assumes the sharing is even without checking. NVIDIA gives the 575 W; the 600 W limit and the 9.2 A rating come from Intel's published design guide; that the card has just one measuring point is a press report about NVIDIA's own version of the card. The rest of the numbers are examples."
    },
    "cite": [
     "NvidiaGeForceRTX5090/backend/tests/test_engine.py::test_no_pin_is_measured_individually_on_any_step",
     "NvidiaGeForceRTX5090/backend/tests/test_engine.py::test_an_uneven_share_overloads_pins_while_the_counter_stays_zero"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "On the step where the sense pins are read, what limit does the card hold, and how much is the connector carrying?",
      "novice": "At the step where the card reads the sense pins, what limit does it find, and how much power is the plug carrying at that moment?"
     },
     "a": {
      "standard": "The sensed limit reads 600 W and the connector carries 0 W: the limit exists before the load. The card is awake on 4 W from the slot, and until the driver loads it works under a lower power-up limit of 375 W. The code table is Intel's; that the card reads first and draws second is the twin's reading of that table's note.",
      "novice": "The limit reads 600 W and the plug is carrying 0 W, so the card knows its limit before it takes anything. It is awake on 4 W from the slot, and while the computer starts up it keeps to a lower limit of 375 W. The table of codes is published by Intel; the exact order of events is the model's reading of it."
     },
     "cite": [
      "NvidiaGeForceRTX5090/backend/tests/test_engine.py::test_the_limit_is_read_before_the_connector_carries_anything",
      "NvidiaGeForceRTX5090/backend/tests/test_engine.py::test_boot_runs_under_the_lower_power_up_limit",
      "NvidiaGeForceRTX5090/backend/tests/test_engine.py::test_the_slot_wakes_the_card_first"
     ]
    },
    {
     "q": {
      "standard": "If the six contacts do not share evenly, what does the watts-above-limit counter do?",
      "novice": "If some pins carry much more than their share, does the card's over-the-limit counter notice?"
     },
     "a": {
      "standard": "Nothing: it stays at 0, because the total has not changed. The twin's test runs an uneven share through the same current divider, overloads individual pins past 9.2 A and asserts the counter still reads zero. A bounded total is not a bounded pin, and that is the cost of one connector with one measurement.",
      "novice": "No. It stays at 0, because the total is the same; only the split changed. The model's test deliberately makes the sharing uneven, pushes single pins past their 9.2 A rating, and shows the counter still reads zero. Keeping the total safe is not the same as keeping each pin safe."
     },
     "cite": [
      "NvidiaGeForceRTX5090/backend/tests/test_engine.py::test_an_uneven_share_overloads_pins_while_the_counter_stays_zero",
      "NvidiaGeForceRTX5090/backend/tests/test_engine.py::test_nothing_is_drawn_above_the_sensed_limit_on_any_step"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 8,
     "field": "pins_monitored_individually",
     "value": 0
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "connector_watts",
     "value": 563
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "card_watts",
     "value": 575
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "headroom_watts",
     "value": 37
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "watts_drawn_above_sensed_limit",
     "value": 0
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "connector_amps",
     "value": 46.92
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "even_share_pin_amps",
     "value": 7.82
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "pin_rating_amps",
     "value": 9.2
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 7,
     "field": "pin_margin",
     "value": 1.18
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 3,
     "field": "sensed_limit_watts",
     "value": 600
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 3,
     "field": "connector_watts",
     "value": 0
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 3,
     "field": "slot_watts",
     "value": 4
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 3,
     "field": "active_limit_watts",
     "value": 375
    },
    {
     "twin": "NvidiaGeForceRTX5090",
     "step": 8,
     "field": "phase",
     "value": "sustained"
    }
   ],
   "bridge": {
    "text": {
     "standard": "The card is fed. What it does with the power is draw frames, and most of what a player feels is not the drawing but the waiting around it. The next module follows one frame from the click to the light.",
     "novice": "The card has its power. What it does with it is draw pictures, many times a second. Next, follow one of those pictures from a mouse click to the light leaving the screen."
    },
    "next": "N2"
   },
   "failures": [
    {
     "twin": "NvidiaGeForceRTX5090",
     "port": 5267,
     "trace": "power",
     "name": "RTX 5090: the plug that is not pushed home",
     "scenario": "half-seated-connector",
     "at": {
      "kind": "phase",
      "value": "sense"
     },
     "label": "Half-seated trace, paused as the card reads its sense pins",
     "q": {
      "standard": "The 16-pin plug is pushed in but stops short of home: the long power pins touch, the two shorter sense pins do not. The card wants 575 W at full load. What limit does the card read from the cable, and how many watts does the connector carry?",
      "novice": "The big power plug on the graphics card is pushed in, but not all the way. The thick pins that carry power are touching. Two short pins that tell the card how much power the cable can safely carry are not. The card would like 575 watts. How much does it take through the plug?"
     },
     "options": [
      "It reads the cable's full rating and draws 575 W through a poor contact",
      "It reads a reduced limit and runs slower",
      "It reads a limit of 0 W and the connector carries nothing"
     ],
     "answer": 2,
     "a": {
      "standard": "Zero, and zero. With both sense pins unconnected the card reads open/open, which is the sense table's 0 W state, so sensedLimitWatts is 0 and connectorWatts is 0 on every step. The card stays dark on the 4 W its slot supplies, and wattsDrawnAboveSensedLimit, the sustained watts above the limit, never leaves 0. A card that ignored the pins would be 563 W over the stated limit. The sense pins are shorter than the power pins for this reason: a plug that is not home says so before any current flows. That open/open means 0 W and that the card must read the pins first is documented; that this card stays dark with its logic awake on slot power, the 4 W and the timings are the twin's reading. What the sense pins do not catch is a plug seated far enough to read a limit but with poor power contacts, because pinsMonitoredIndividually is still 0.",
      "novice": "None. The two short pins are short on purpose: if the plug is not all the way in, they do not touch, and the card reads that as a cable that may carry nothing. So the card takes 0 watts through the plug and stays dark, running only its small control circuits on the 4 watts the slot underneath it supplies. A card that ignored those pins would be pulling 563 watts more than it had been told was safe. The rule that untouched pins mean no power is published; that this card sits dark in exactly this way is this model's reading. One thing the short pins cannot catch: a plug pushed in far enough for them to touch, but with a poor grip on the power pins. Nothing on the card watches each power pin by itself."
     },
     "cite": [
      "NvidiaGeForceRTX5090/backend/tests/test_scenarios.py::test_the_connector_never_carries_more_than_the_stated_limit",
      "NvidiaGeForceRTX5090/backend/tests/test_scenarios.py::test_the_failure_is_real",
      "NvidiaGeForceRTX5090/backend/tests/test_scenarios.py::test_both_power_ledgers_still_close",
      "NvidiaGeForceRTX5090/backend/tests/test_scenarios.py::test_the_counterfactual_is_the_sense_tables_own_row"
     ],
     "pins": [
      {
       "step": 0,
       "field": "demandWatts",
       "value": 575
      },
      {
       "step": 3,
       "field": "senseCode",
       "value": "open/open"
      },
      {
       "step": 3,
       "field": "sensedLimitWatts",
       "value": 0
      },
      {
       "agg": "max",
       "field": "connectorWatts",
       "value": 0
      },
      {
       "agg": "max",
       "field": "wattsDrawnAboveSensedLimit",
       "value": 0
      },
      {
       "step": 5,
       "field": "cardWatts",
       "value": 4
      },
      {
       "step": 3,
       "field": "ignoredAboveLimitWatts",
       "value": 563
      },
      {
       "agg": "max",
       "field": "pinsMonitoredIndividually",
       "value": 0
      }
     ]
    }
   ]
  },
  {
   "id": "N2",
   "title": "The frame's journey",
   "core": false,
   "idea": {
    "standard": "Between a click and the light from the screen, a frame is sampled, rendered, queued and scanned out — and today most of its pixels are inferred. Four twins each take one stretch of that journey and keep a ledger of it: where time waits, which pixels were computed, and what each technique costs.",
    "novice": "Between a mouse click and the picture changing, a lot happens: the game reads the click, the graphics card draws a picture (a frame), and the screen shows it. Four models each follow one part of that trip and keep count of where the time goes and what each trick costs."
   },
   "prereqs": [],
   "background": {
    "standard": "A frame is one image; the CPU prepares it (reads input, simulates, submits draw calls) and the GPU renders it. A game is GPU-bound when the GPU is the slower of the two. The render queue is where a prepared frame waits for the GPU. Latency here is click-to-photon time. Refresh is the display redrawing itself; variable refresh (G-SYNC) lets the display wait for the GPU within a range. DLSS Super Resolution renders fewer pixels and infers the rest; frame generation infers whole frames between rendered ones. GeForce NOW renders in a datacenter and streams video. All four ledgers use illustrative times; where a figure is NVIDIA's the answers say so.",
    "novice": "A frame is one picture. The computer's main chip (the CPU) gets each frame ready — it reads your mouse and works out what happened — and the graphics chip (the GPU) draws it. When the GPU is the slower of the two, finished work piles up waiting for it; that waiting line is called the render queue. Latency means the delay between your click and the screen showing it. Refresh is the screen redrawing itself, so many times a second, written Hz. DLSS is NVIDIA's name for having an AI model fill in pixels, or whole frames, that the GPU did not draw. GeForce NOW runs the game on a computer far away and sends you video. The times in these models are examples unless the answer says a figure is NVIDIA's."
   },
   "objectives": [
    {
     "standard": "Locate where a GPU-bound frame waits, and say what Reflex moves and what it leaves alone.",
     "novice": "Say where a frame waits when the graphics chip is the slow part, and what NVIDIA Reflex changes about that."
    },
    {
     "standard": "Separate the displayed frame rate from the rate at which input is read once frames are generated.",
     "novice": "Tell apart how many pictures a second you see from how many times a second the game reads your mouse."
    },
    {
     "standard": "Say what variable refresh settles inside its range and what returns outside it, and what a cloud stream gives up when its path narrows.",
     "novice": "Say when a G-SYNC screen fixes tearing and when it cannot, and what a streamed game gives up when the connection gets worse."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaReflex",
     "port": 5280,
     "pageTitle": "NVIDIA Reflex Inside",
     "trace": "click",
     "name": {
      "standard": "Reflex: one click to photons",
      "novice": "Reflex: one click, followed to the screen"
     },
     "links": [
      {
       "kind": "tour",
       "id": "queue-deleted",
       "label": "Guided tour, where the render queue is emptied",
       "lockedLabel": "Guided tour, at the hand-off to the GPU",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "queue",
       "label": "Click ledger, at the hand-off with no queue",
       "lockedLabel": "Click ledger, at the hand-off to the GPU",
       "how": {
        "standard": "The ledger has two columns: this run, and the same frame loop with Reflex off. Read both at this step and again at the last ledger step.",
        "novice": "The table has two columns: with Reflex, and the same game without it. Compare them at this step, then again at the end."
       }
      }
     ]
    },
    {
     "twin": "NvidiaDLSS",
     "port": 5279,
     "pageTitle": "NVIDIA DLSS Inside",
     "trace": "pixels",
     "name": {
      "standard": "DLSS: one second of 4K as a pixel ledger",
      "novice": "DLSS: one second of picture, pixel by pixel"
     },
     "note": {
      "standard": "Reflex shortened the wait around the frame. DLSS changes what a frame is: fewer pixels rendered, and whole frames made from two rendered ones. The question to carry in is what that does to the thing Reflex was protecting, the age of your input.",
      "novice": "Reflex cut the waiting around each picture. DLSS changes the pictures themselves: the graphics chip draws fewer dots, and an AI model makes up whole pictures in between. Watch what that does to how quickly the game reacts to you."
     },
     "links": [
      {
       "kind": "tour",
       "id": "one-pixel-in-sixteen",
       "label": "Guided tour, at one pixel in sixteen",
       "lockedLabel": "Guided tour, at the pixel count",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "latency",
       "label": "Pixel ledger, at the cost to input"
      }
     ]
    },
    {
     "twin": "NvidiaGSync",
     "port": 5278,
     "pageTitle": "NVIDIA G-SYNC Inside",
     "trace": "frames",
     "name": {
      "standard": "G-SYNC: 68 uneven frames, shown three ways",
      "novice": "G-SYNC: uneven frames on three kinds of screen"
     },
     "note": {
      "standard": "The frame is finished; now the display has to show it. A fixed refresh either tears the frame or makes it wait for the next scan. This twin shows the same frames on a display that waits for the GPU instead, and then pushes the frame rate out of the display's range in both directions.",
      "novice": "The picture is drawn; now the screen has to show it. An ordinary screen redraws on its own clock, so a picture that arrives at the wrong moment is either cut in two (a tear) or made to wait. This model shows the same pictures on a screen that waits for the graphics chip instead."
     },
     "links": [
      {
       "kind": "tour",
       "id": "display-waits-for-the-gpu",
       "label": "Guided tour, where the display waits for the GPU",
       "lockedLabel": "Guided tour, at the uneven frames",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "low",
       "label": "Frame trace, below the floor"
      }
     ]
    },
    {
     "twin": "NvidiaGeForceNOW",
     "port": 5281,
     "pageTitle": "NVIDIA GeForce NOW Inside",
     "trace": "stream",
     "name": {
      "standard": "GeForce NOW: one click through the cloud",
      "novice": "GeForce NOW: a click sent to a faraway computer"
     },
     "note": {
      "standard": "The same journey with the GPU moved to a datacenter. The stages are the ones you have already met, plus two network crossings and a video encode and decode. Compare its round trip with the Reflex ledger's: both are illustrative, and the difference between them is the network.",
      "novice": "The same trip, but the graphics chip is now in a building far away. Everything you have seen still happens, and on top of it the click has to travel there and the picture has to travel back as video. Compare the total with the Reflex model's; the extra is the network."
     },
     "links": [
      {
       "kind": "tour",
       "id": "round-trip-is-the-budget",
       "label": "Guided tour, where the round trip is the budget",
       "lockedLabel": "Guided tour, at the round trip",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "adapt",
       "label": "Stream trace, as the path narrows and the stream adapts",
       "lockedLabel": "Stream trace, after the path narrows"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "In a GPU-bound game, Reflex cuts the time from click to photons. In the twin's ledger, where does the saved time come from?",
     "novice": "When the graphics chip is the slow part, NVIDIA Reflex makes the game react to a click sooner. In the model's table, where does the saved time come from?"
    },
    "options": [
     {
      "standard": "The GPU renders the frame faster",
      "novice": "The graphics chip draws the picture faster"
     },
     {
      "standard": "The frame no longer waits in the render queue: the CPU waits before it samples input instead",
      "novice": "The picture no longer waits in line for the graphics chip: the game waits a moment before reading the mouse instead"
     },
     {
      "standard": "The display scans the frame out faster",
      "novice": "The screen shows the picture faster"
     }
    ],
    "answer": 1,
    "reveal": {
     "standard": "From the queue. The GPU render line is 10 ms in both columns, and it is the longest stage; Reflex does not touch it. Without Reflex the finished frame is blocked for 6 ms by back pressure and then waits 10 ms in the render queue, 16 ms in which nothing is computed and the click ages. With Reflex the CPU sleeps before it samples input, so the frame is handed over as the GPU comes free: the queue line reads 0 ms and the click reaches photons at 23.5 ms on the clock instead of 40. Adding the stage times would give 25 ms, but NVIDIA says the stages overlap and that adding them does not give a correct total, so the twin reads latency off one clock. Both columns run at 100 frames a second. What is sourced: NVIDIA describes Reflex as eliminating the render queue and reducing CPU back pressure, and says the stages overlap. What is the model's: how much they overlap (NVIDIA names which stages, not by how much); its SDK empties the queue rather than disabling it; and NVIDIA allows a frame-rate cost of up to 4% where the twin holds the rate unchanged.",
     "novice": "From the waiting line. The drawing itself takes 10 ms with or without Reflex. Without it, the finished work is held up for 6 ms and then waits 10 ms in line for the graphics chip. That is 16 ms of doing nothing while your click gets older. With Reflex the game pauses first and reads the mouse later, so the work arrives just as the graphics chip is free: the wait reads 0 ms, and the click shows on screen after 23.5 ms instead of 40. If you added up the time each step takes you would get 25 ms, but some steps start before the one in front has finished, so the clock says 23.5. Both versions draw 100 pictures a second. NVIDIA itself says Reflex removes that queue, and that the steps overlap. Three things are the model's simplification: how much the steps overlap is the model's guess, the queue is emptied and not switched off, and NVIDIA says Reflex can cost up to 4% of frame rate where the model shows none."
    },
    "cite": [
     "NvidiaReflex/backend/tests/test_engine.py::test_the_click_never_waits_in_the_render_queue",
     "NvidiaReflex/backend/tests/test_engine.py::test_the_same_frame_loop_without_reflex_does_queue_the_frame",
     "NvidiaReflex/backend/tests/test_engine.py::test_the_idle_time_is_moved_not_destroyed"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Reflex took 16.5 ms off this click. When does it take nothing off?",
      "novice": "Reflex saved 16.5 ms here. When would it save nothing?"
     },
     "a": {
      "standard": "When the CPU is the bottleneck. Then the GPU is waiting for frames, the render queue is already empty, and there is nothing to move. The twin's test runs that machine and finds the two ledgers equal. In the GPU-bound trace the saving is the 16 ms hand-off line plus the half millisecond a free GPU gets as a head start on the driver's last packets, 16.5 ms in all; every other stage lasts the same in both columns, the 10 ms render included.",
      "novice": "When the main chip, not the graphics chip, is the slow part. Then nothing is waiting in line, so there is no wait to remove; the model's test runs that case and the two tables come out the same. In the case you watched, the saving is 16.5 ms: that one 16 ms wait, plus half a millisecond because the graphics chip can start a little early when nothing is in line. Every other step takes the same time in both tables."
     },
     "cite": [
      "NvidiaReflex/backend/tests/test_engine.py::test_reflex_saves_nothing_when_the_cpu_is_the_bottleneck",
      "NvidiaReflex/backend/tests/test_engine.py::test_gpu_render_is_the_unique_longest_stage_and_reflex_leaves_it_alone",
      "NvidiaReflex/backend/tests/test_engine.py::test_the_ledgers_agree_until_the_hand_off_and_differ_only_there"
     ]
    },
    {
     "q": {
      "standard": "With 4× frame generation the panel is sent 236 frames a second. How often is input read, and what share of the displayed pixels was rendered?",
      "novice": "With DLSS making three extra pictures for each real one, the screen shows 236 pictures a second. How often does the game read your mouse, and how many of the dots on screen did the graphics chip really draw?"
     },
     "a": {
      "standard": "Input is read 59 times a second, once per rendered frame, and 1 pixel in 16 is rendered: a quarter of the pixels in a quarter of the frames. The later rendered frame is also held back 3 frame intervals, 12.712 ms, so the generated ones can be shown in order. The fifteen-in-sixteen figure and the hold-back ordering are NVIDIA's own (its frame-generation programming guide). The two model run times are NVIDIA's published figures for a GeForce RTX 5090 at 4K (1.05 ms Super Resolution, 3.32 ms for 4X frame generation); at that cost the second fits 59 rendered frames, so the 240 Hz panel is sent 236 frames. The scene's render time is illustrative, and DLSS 5, released in September 2026, is not modelled.",
      "novice": "59 times a second: once for each picture that was really drawn, not 236. And only 1 dot in 16 was drawn by the graphics chip; the AI model filled in the rest. The real picture is also held back for about 12.7 ms so the made-up ones can be shown before it. NVIDIA publishes the 15-out-of-16 figure and the holding back. The time the AI models take is NVIDIA's own published figure for its fastest card, and with it the game can draw 59 pictures a second, so the screen gets 236 where it has room for 240. How long the game takes to draw is an example, and the newest DLSS version (DLSS 5) is not in this model."
     },
     "cite": [
      "NvidiaDLSS/backend/tests/test_engine.py::test_input_is_sampled_at_the_rendered_rate_never_the_displayed_rate",
      "NvidiaDLSS/backend/tests/test_engine.py::test_the_ledger_reproduces_nvidias_fifteen_of_sixteen",
      "NvidiaDLSS/backend/tests/test_engine.py::test_hold_back_is_multiplier_minus_one_display_intervals"
     ]
    },
    {
     "q": {
      "standard": "Inside the display's range, how many frames tear or wait on the variable-refresh path? And what happens below the floor?",
      "novice": "While the frame rate stays inside what the G-SYNC screen can follow, how many pictures tear or have to wait? And what happens when the game runs slower than that?"
     },
     "a": {
      "standard": "None: torn frames and milliseconds waited for refresh both read 0 on every step, while the fixed-refresh columns beside them do not. Below the floor the display cannot wait any longer and repeats the previous frame — 13 repeat scans for the 8 slow frames — and above the ceiling the old tear-or-wait choice returns for 16 frames. The mechanism is sourced; the numbers are not. The twin's panel is its own: Pulsar's 360 Hz ceiling with a 48 Hz minimum, the figure NVIDIA's monitor list gives for 1,053 of 1,258 G-SYNC Compatible monitors. NVIDIA lists the four 360 Hz Pulsar monitors at 1 to 360 Hz. How repeats are placed is the twin's own rule.",
      "novice": "None. The counters for torn pictures and for time spent waiting both read 0 all the way through, while the ordinary screens beside it tear or wait. When the game is too slow for the screen to keep waiting, the screen shows the previous picture again — 13 repeats for 8 slow pictures. When the game is too fast, the old choice between tearing and waiting comes back for 16 pictures. How it works is documented. The numbers are examples: the model's screen is made up. Its lower limit, 48 Hz, is the one most G-SYNC Compatible screens list, but the Pulsar screens it is modelled on are listed as following the game all the way down to 1 Hz."
     },
     "cite": [
      "NvidiaGSync/backend/tests/test_engine.py::test_hero_counters_are_zero_on_every_step",
      "NvidiaGSync/backend/tests/test_engine.py::test_below_the_floor_the_display_repeats_frames",
      "NvidiaGSync/backend/tests/test_engine.py::test_above_the_ceiling_variable_refresh_is_vsync_at_the_maximum_rate"
     ]
    },
    {
     "q": {
      "standard": "In the cloud stream's round trip, how much is network? And when the path narrows, what does the stream give up?",
      "novice": "When the game is streamed, how much of the delay is the network? And when the connection gets worse, what does the stream give up?"
     },
     "a": {
      "standard": "23.5 ms of the 42.5 ms round trip, more than half. When the link falls from 100 to 24 Mb/s, 9 frames miss their deadline before the stream reacts; it then steps from 3840 to 1920 pixels wide and keeps 120 frames a second, and the count of late frames stops at 38. It gives up resolution to keep its deadline. The ledger's times are illustrative, and NVIDIA does not publish its adaptation rules: the trigger and the chosen step are the twin's reading.",
      "novice": "23.5 ms out of 42.5 ms — more than half the delay is travel. When the connection drops from 100 to 24 megabits a second, 9 pictures arrive late before the stream reacts. It then sends a smaller picture (1920 dots wide, down from 3840) and keeps sending 120 a second; the late count stops at 38. It gives up sharpness to stay on time. The times are examples, and NVIDIA does not publish exactly when or how it steps down, so that part is the model's own."
     },
     "cite": [
      "NvidiaGeForceNOW/backend/tests/test_engine.py::test_the_network_spends_most_of_the_budget",
      "NvidiaGeForceNOW/backend/tests/test_engine.py::test_nine_frames_are_late_before_the_stream_reacts",
      "NvidiaGeForceNOW/backend/tests/test_engine.py::test_the_stream_adapts_resolution_and_bitrate_and_keeps_its_frame_rate"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaReflex",
     "step": 6,
     "field": "stage_ms",
     "value": 0.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 6,
     "field": "cf_stage_ms",
     "value": 16.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 6,
     "field": "cf_ms_waiting_in_render_queue",
     "value": 10.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 6,
     "field": "cf_ms_blocked_by_back_pressure",
     "value": 6.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 6,
     "field": "ms_waiting_in_render_queue",
     "value": 0.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 7,
     "field": "stage_ms",
     "value": 10.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 7,
     "field": "cf_stage_ms",
     "value": 10.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 9,
     "field": "click_age_ms",
     "value": 23.5
    },
    {
     "twin": "NvidiaReflex",
     "step": 9,
     "field": "stage_sum_ms",
     "value": 25.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 9,
     "field": "cf_click_age_ms",
     "value": 40.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 9,
     "field": "frames_per_second",
     "value": 100.0
    },
    {
     "twin": "NvidiaReflex",
     "step": 9,
     "field": "cf_frames_per_second",
     "value": 100.0
    },
    {
     "twin": "NvidiaDLSS",
     "step": 3,
     "field": "frame_multiplier",
     "value": 4
    },
    {
     "twin": "NvidiaDLSS",
     "step": 3,
     "field": "displayed_hz",
     "value": 236.0
    },
    {
     "twin": "NvidiaDLSS",
     "step": 3,
     "field": "input_sample_hz",
     "value": 59.0
    },
    {
     "twin": "NvidiaDLSS",
     "step": 3,
     "field": "rendered_share_den",
     "value": 16
    },
    {
     "twin": "NvidiaDLSS",
     "step": 3,
     "field": "hold_back_intervals",
     "value": 3
    },
    {
     "twin": "NvidiaDLSS",
     "step": 3,
     "field": "hold_back_ms",
     "value": 12.712
    },
    {
     "twin": "NvidiaGSync",
     "step": 5,
     "field": "frames_rendered",
     "value": 68
    },
    {
     "twin": "NvidiaGSync",
     "step": 5,
     "field": "torn_frames",
     "value": 0
    },
    {
     "twin": "NvidiaGSync",
     "step": 5,
     "field": "ms_waited_for_refresh",
     "value": 0.0
    },
    {
     "twin": "NvidiaGSync",
     "step": 3,
     "field": "frames_below_range",
     "value": 8
    },
    {
     "twin": "NvidiaGSync",
     "step": 3,
     "field": "repeated_scans",
     "value": 13
    },
    {
     "twin": "NvidiaGSync",
     "step": 4,
     "field": "frames_above_range",
     "value": 16
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 8,
     "field": "round_trip_us",
     "value": 42500
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 8,
     "field": "network_us",
     "value": 23500
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 9,
     "field": "link_capacity_mbps",
     "value": 100.0
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 10,
     "field": "link_capacity_mbps",
     "value": 24.0
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 10,
     "field": "frames_past_deadline",
     "value": 9
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 10,
     "field": "stream_width",
     "value": 3840
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 11,
     "field": "stream_width",
     "value": 1920
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 11,
     "field": "stream_fps",
     "value": 120
    },
    {
     "twin": "NvidiaGeForceNOW",
     "step": 11,
     "field": "frames_past_deadline",
     "value": 38
    }
   ],
   "lab": {
    "twin": "NvidiaGSync",
    "port": 5278,
    "id": "cap-under-the-ceiling",
    "title": "Cap under the ceiling",
    "difficulty": 1,
    "label": "Open the lab: Cap under the ceiling",
    "goal": {
     "standard": "Start from the panel this module played, with no frame-rate cap. Some frames finish faster than the panel can scan, and those wait or tear. Keep every frame out of that band without giving up frames the display could have shown.",
     "novice": "Begin with the monitor you just watched and no speed limit on the game. For part of the run the game is faster than the monitor, and those frames wait or get cut in two. Stop that happening without slowing the game more than you need to."
    },
    "lever": {
     "standard": "The lever is a frame-rate cap, read against the panel's maximum refresh.",
     "novice": "The thing to change is the speed limit on the game, compared with the fastest the monitor can redraw."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab and read its goal and constraints. Set the inputs in the panel, and the map and telemetry below replay your scenario through the same pure engine. Run and grade scores the trace: every constraint is measured from the run, not taken on trust, so an idle system cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Change the numbers in the panel, and the picture underneath replays what your settings do. Then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "NvidiaGSync/backend/tests/test_labs.py::test_lab_invariants",
     "NvidiaGSync/backend/tests/test_labs.py::test_lab_one_a_cap_at_the_ceiling_costs_nothing"
    ]
   },
   "bridge": {
    "text": {
     "standard": "Every frame so far had a whole GPU to itself. In a datacenter a GPU is too expensive to hand to one user who is not using all of it. The next module shares one, two different ways.",
     "novice": "So far one player had a whole graphics chip. In a data center these chips cost too much to leave half idle, so several people share them. The next module shows two ways of sharing."
    },
    "next": "N3"
   },
   "failures": [
    {
     "twin": "NvidiaReflex",
     "port": 5280,
     "trace": "click",
     "name": "Reflex: the game the CPU holds back",
     "scenario": "cpu-bound",
     "at": {
      "kind": "phase",
      "value": "queue"
     },
     "label": "CPU-bound trace, paused at the hand-off to the GPU",
     "q": {
      "standard": "Reflex removed the render queue when the GPU was the bottleneck. Now the CPU is the slow part: it needs longer for each frame than the GPU does, and the game runs at about 143 frames a second. With Reflex on, how much sooner does the click reach the screen than with Reflex off?",
      "novice": "Reflex made a click show up sooner when the graphics chip was the slow part, by stopping finished pictures from waiting in a line. In this game the main processor is the slow part, and the game shows about 143 pictures a second. With Reflex switched on, how much sooner does your click show on the screen?"
     },
     "options": [
      "Sooner by about as much as before",
      "No sooner: the two runs are the same",
      "Later: the pacing sleep now adds delay"
     ],
     "answer": 1,
     "a": {
      "standard": "No sooner. Click to photons is 19 ms on the clock with Reflex on and 19 ms with it off, and the two runs match stage for stage: 12 ms at the hand-off in both. Reflex works by making the CPU wait so that no finished frame stands in the render queue. Here the GPU is always ready first, so no frame ever queues: the render-queue wait is 0 ms in both runs on every step, and the Reflex sleep is 0 ms because there is nothing to wait for. The frame rate is about 143 fps either way. The precondition was the queue, and without it the feature has nothing to delete. NVIDIA's own table lists no latency reduction when CPU bound; that the saving is exactly zero is this twin's frame-loop model, and NVIDIA's Low Latency Boost, a slight CPU-bound gain, is not modelled. Timings are illustrative.",
      "novice": "No sooner at all. The click takes 19 thousandths of a second to reach the screen with Reflex on, and 19 with it off. Every step takes the same time in both. Reflex helps by getting rid of a line of finished pictures waiting for the graphics chip. In this game the graphics chip is the fast part and is always waiting for work, so that line never forms, and there is nothing for Reflex to remove. The game shows about 143 pictures a second either way. NVIDIA says the same in its own documents: no gain when the processor is the slow part. That the gain is exactly nothing is how this model works it out, and the times are examples."
     },
     "cite": [
      "NvidiaReflex/backend/tests/test_scenarios.py::test_reflex_removes_nothing_because_there_was_no_queue",
      "NvidiaReflex/backend/tests/test_scenarios.py::test_the_zero_comes_from_the_frame_loop_not_from_this_file",
      "NvidiaReflex/backend/tests/test_scenarios.py::test_latency_is_read_off_the_clock_not_summed",
      "NvidiaReflex/backend/tests/test_scenarios.py::test_the_frame_rate_does_not_change"
     ],
     "pins": [
      {
       "step": 9,
       "field": "clickAgeMs",
       "value": 19.0
      },
      {
       "step": 9,
       "field": "cfClickAgeMs",
       "value": 19.0
      },
      {
       "step": 6,
       "field": "clickAgeMs",
       "value": 12.0
      },
      {
       "step": 6,
       "field": "cfClickAgeMs",
       "value": 12.0
      },
      {
       "agg": "max",
       "field": "msWaitingInRenderQueue",
       "value": 0.0
      },
      {
       "agg": "max",
       "field": "cfMsWaitingInRenderQueue",
       "value": 0.0
      },
      {
       "agg": "max",
       "field": "pacerSleepMs",
       "value": 0.0
      },
      {
       "step": 0,
       "field": "framesPerSecond",
       "value": 142.85714285714286
      },
      {
       "step": 0,
       "field": "cfFramesPerSecond",
       "value": 142.85714285714286
      }
     ]
    },
    {
     "twin": "NvidiaDLSS",
     "port": 5279,
     "trace": "pixels",
     "name": "DLSS: the counter holds and the input starves",
     "scenario": "input-starved",
     "at": {
      "kind": "phase",
      "value": "ceiling"
     },
     "label": "Input-starved trace, paused at the last multiplier",
     "q": {
      "standard": "The main trace runs a fixed 4X: 59 rendered frames, 236 on a 240 Hz panel. Turn Dynamic Multi Frame Generation on and the scene gets heavier. The multiplier goes to 5X and then 6X, so the panel gets all 240 frames and the frame-rate counter holds. How often is your input read at 6X on a full panel, and what happens when the scene gets heavier still, with 6X the last multiplier there is?",
      "novice": "The game draws 59 pictures a second itself and DLSS makes up enough to show 236. Then a setting that picks the number of made-up pictures by itself is switched on, and the game gets harder to draw. DLSS makes up more and more, so the screen shows a full 240 and the number in the corner holds. How often does the game look at your mouse and keyboard now? And what happens when the game gets harder still?"
     },
     "options": [
      "Input is still read 240 times a second; the panel keeps its 240 frames however heavy the scene",
      "Input is read 40 times a second; heavier still, the panel gets 228 and then 174 frames for its 240 slots",
      "Input is read 40 times a second; heavier still, frame generation switches off"
     ],
     "answer": 1,
     "a": {
      "standard": "Input is read once per rendered frame: 59 times a second at the fixed 4X, then 48 at 5X and 40 at 6X while the display shows a full 240 Hz. A third of the input rate is gone behind a counter that went up, from 236 to 240. At 6X 1 pixel in 24 is rendered, and the newest rendered frame is held back 20.833 ms where it was 16.667 ms at 5X. Heavier still, 38 rendered frames at 6X give 228 and then 29 give 174; the panel has 240 slots, and the shortfall is its own ledger row: 99,532,800 pixels, then 547,430,400. Rendered, upscaled and generated pixels still equal the displayed pixels on every step (pixelsUnaccounted is 0). NVIDIA documents the 5X and 6X modes, that Dynamic Multi Frame Generation changes the multiplier as the game runs, and the model run times at 2X and 4X on a GeForce RTX 5090. Which multiplier Dynamic mode picks, the 5X and 6X run times (a straight line through NVIDIA's two figures), the hold-back in milliseconds and what a panel does with 174 frames are the twin's reading. Scene render times are illustrative.",
      "novice": "The game looks at your hands once for every picture it draws itself, and never for a picture DLSS made. So it looks 59 times a second at first, then 48, then 40, while the screen fills up to 240 and the number in the corner says so. The game feels slower to respond and nothing on screen tells you why. By this point only 1 dot in every 24 is drawn by the game. When the game gets harder still, DLSS is already making as many extra pictures as it can, and the screen gets 228 pictures, and then 174, for 240 places. Those missing pictures are counted, not hidden. NVIDIA publishes the modes and how long its models take; exactly when each mode is chosen is this model's reading, and the game speeds are examples."
     },
     "cite": [
      "NvidiaDLSS/backend/tests/test_scenarios.py::test_input_is_read_once_per_rendered_frame_on_every_step",
      "NvidiaDLSS/backend/tests/test_scenarios.py::test_the_pixel_ledger_sums_on_every_step",
      "NvidiaDLSS/backend/tests/test_scenarios.py::test_the_panel_holds_240_while_the_input_rate_falls",
      "NvidiaDLSS/backend/tests/test_scenarios.py::test_when_the_multiplier_runs_out_the_shortfall_is_a_counted_row"
     ],
     "pins": [
      {
       "step": 0,
       "field": "inputSampleHz",
       "value": 48.0
      },
      {
       "step": 1,
       "field": "inputSampleHz",
       "value": 40.0
      },
      {
       "step": 2,
       "field": "inputSampleHz",
       "value": 38.0
      },
      {
       "step": 3,
       "field": "inputSampleHz",
       "value": 29.0
      },
      {
       "step": 0,
       "field": "frameMultiplier",
       "value": 5
      },
      {
       "step": 1,
       "field": "frameMultiplier",
       "value": 6
      },
      {
       "step": 2,
       "field": "frameMultiplier",
       "value": 6
      },
      {
       "step": 3,
       "field": "frameMultiplier",
       "value": 6
      },
      {
       "step": 0,
       "field": "displayedHz",
       "value": 240.0
      },
      {
       "step": 1,
       "field": "displayedHz",
       "value": 240.0
      },
      {
       "step": 2,
       "field": "displayedHz",
       "value": 228.0
      },
      {
       "step": 3,
       "field": "displayedHz",
       "value": 174.0
      },
      {
       "step": 3,
       "field": "framesOut",
       "value": 174
      },
      {
       "step": 3,
       "field": "displaySlots",
       "value": 240
      },
      {
       "step": 1,
       "field": "renderedShareDen",
       "value": 24
      },
      {
       "step": 0,
       "field": "holdBackMs",
       "value": 16.667
      },
      {
       "step": 1,
       "field": "holdBackMs",
       "value": 20.833
      },
      {
       "step": 2,
       "field": "holdBackMs",
       "value": 21.93
      },
      {
       "step": 2,
       "field": "pixelsShortOfPanel",
       "value": 99532800
      },
      {
       "step": 3,
       "field": "pixelsShortOfPanel",
       "value": 547430400
      },
      {
       "agg": "max",
       "field": "pixelsUnaccounted",
       "value": 0
      }
     ]
    },
    {
     "twin": "NvidiaGSync",
     "port": 5278,
     "trace": "frames",
     "name": "G-SYNC: held below the panel's minimum",
     "scenario": "below-the-floor",
     "at": {
      "kind": "phase",
      "value": "held"
     },
     "label": "Below-the-floor trace, paused at 30 frames a second",
     "q": {
      "standard": "Variable refresh let the display wait for each frame. Now the game's frame rate slides under the panel's minimum refresh rate and stays there, at 30 and then 15 frames a second. The display can no longer simply wait. What does it do, and does any frame tear?",
      "novice": "With G-SYNC the screen waits for each new picture from the game. But a screen cannot wait for ever: it has to be redrawn every so often. The game now slows to 30 and then 15 pictures a second, slower than the screen can be left alone. What does the screen do, and is any picture torn in two?"
     },
     "options": [
      "It falls back to a fixed refresh, and frames tear",
      "It scans the previous frame again, and nothing tears",
      "It holds each frame for as long as the GPU takes, and nothing tears"
     ],
     "answer": 1,
     "a": {
      "standard": "It scans the previous frame again. A panel cannot be left unrefreshed past its hold limit, so below the minimum the display repeats: each frame is shown twice at 30 frames a second and four times at 15. The count is exact: 37 repeat scans for 30 rendered frames, 19 of them by the end of the held step, with 22 frames below the range in all. tornFrames is 0 on every step. The price shows at the crossing, where 2 frames arrived while a repeat scan was under way and waited 2.639 ms between them for it to finish; that wait has its own row. Re-scanning below the minimum is documented behaviour of variable-refresh displays. The floor used here, every frame time and the rule that places the repeats are the twin's reading, and the current Pulsar monitors are reported not to use this compensation at all.",
      "novice": "It shows the picture it already has a second time. At 30 pictures a second each one is shown twice, and at 15 each is shown four times. Nothing is torn. The model counts every extra redraw: 37 of them for 30 pictures. There is a small cost at the moment the game first drops too low: 2 pictures arrived while the screen was in the middle of a redraw and had to wait a few thousandths of a second for it to finish. That wait is counted as well. Screens of this kind are known to work this way, but the exact point where it starts and the timing are this model's choices, and the newest monitors are reported to handle slow games differently."
     },
     "cite": [
      "NvidiaGSync/backend/tests/test_scenarios.py::test_no_frame_is_torn_on_any_step",
      "NvidiaGSync/backend/tests/test_scenarios.py::test_the_repeat_count_is_exact",
      "NvidiaGSync/backend/tests/test_scenarios.py::test_the_panel_is_never_left_past_its_hold_limit_or_rescanned_too_soon",
      "NvidiaGSync/backend/tests/test_scenarios.py::test_the_wait_at_the_crossing_is_counted_and_bounded"
     ],
     "pins": [
      {
       "step": 3,
       "field": "stepSlowestFps",
       "value": 30.0
      },
      {
       "step": 4,
       "field": "stepSlowestFps",
       "value": 15.0
      },
      {
       "step": 4,
       "field": "repeatedScans",
       "value": 37
      },
      {
       "step": 4,
       "field": "framesRendered",
       "value": 30
      },
      {
       "step": 3,
       "field": "repeatedScans",
       "value": 19
      },
      {
       "step": 4,
       "field": "framesBelowRange",
       "value": 22
      },
      {
       "agg": "max",
       "field": "tornFrames",
       "value": 0
      },
      {
       "step": 4,
       "field": "repeatCollisions",
       "value": 2
      },
      {
       "step": 4,
       "field": "msWaitedOutsideRange",
       "value": 2.639
      }
     ]
    },
    {
     "twin": "NvidiaGeForceNOW",
     "port": 5281,
     "trace": "stream",
     "name": "GeForce NOW: the path falls below the lowest rung",
     "scenario": "path-collapses",
     "at": {
      "kind": "phase",
      "value": "starve"
     },
     "label": "Path-collapse trace, paused with the stream at its lowest rung",
     "q": {
      "standard": "When the path narrowed before, the stream gave up resolution to keep its frames on time. Now capacity falls to 8 Mbit/s, and the lowest rung the stream has needs 12 Mbit/s. There is no smaller picture to switch to. What does the stream do with the frames it cannot deliver on time?",
      "novice": "When the internet connection got worse before, the game stream sent a smaller picture and stayed smooth. Now the connection drops to 8 million bits a second, and the smallest picture the stream can send needs 12 million. It cannot shrink the picture any further. What happens to the pictures that will not arrive in time?"
     },
     "options": [
      "It sends them all late, and the delay keeps growing",
      "It drops them at the sender and counts each one",
      "It ends the session"
     ],
     "answer": 1,
     "a": {
      "standard": "It drops them, and counts them. At the collapse the stream is still at its old bitrate: the queue wait reaches 425,001 µs, the round trip 507,751 µs, and 11 frames arrive past their deadline. The stream steps down to its lowest rung, 12 Mbit/s at 60 frames a second, which still does not fit through 8, so the sender drops what would be late: 35 frames by the end of that step and 55 by the end of the session. Nothing sent at the floor is late (framesPastDeadline stays at 11), and every frame produced is either sent or dropped: 192 sent, 55 dropped. The seven stages still sum to the round trip on every step, and no game data reaches the device. A late frame in a game is worth less than no frame, which is why the loss is taken at the sender. NVIDIA states a minimum connection speed and publishes nothing about behaviour below it; the rung, the path and the drop-if-late rule are the twin's reading.",
      "novice": "It throws them away before sending them, and counts every one. For a moment the stream is still trying to send the big picture, a queue builds up, and the delay from click to screen reaches about half a second; 11 pictures arrive too late. Then the stream switches to its smallest picture. That still does not fit, so the computer in the cloud stops sending any picture that would arrive late: 55 are dropped by the end, and 192 are sent. In a game a late picture is worse than a missing one, because it shows you something that is no longer true. NVIDIA says what connection speed you need and does not say what happens below it; this is the model's own reading."
     },
     "cite": [
      "NvidiaGeForceNOW/backend/tests/test_scenarios.py::test_the_seven_stages_still_sum_to_the_round_trip_on_every_step",
      "NvidiaGeForceNOW/backend/tests/test_scenarios.py::test_frames_are_dropped_and_every_frame_is_counted",
      "NvidiaGeForceNOW/backend/tests/test_scenarios.py::test_no_frame_is_late_once_the_sender_drops",
      "NvidiaGeForceNOW/backend/tests/test_scenarios.py::test_the_path_really_is_below_the_lowest_rung",
      "NvidiaGeForceNOW/backend/tests/test_scenarios.py::test_the_device_counters_do_not_move"
     ],
     "pins": [
      {
       "step": 10,
       "field": "linkCapacityMbps",
       "value": 8.0
      },
      {
       "step": 11,
       "field": "bitrateMbps",
       "value": 12.0
      },
      {
       "step": 12,
       "field": "streamFps",
       "value": 60
      },
      {
       "step": 10,
       "field": "queueDelayUs",
       "value": 425001
      },
      {
       "step": 10,
       "field": "roundTripUs",
       "value": 507751
      },
      {
       "step": 10,
       "field": "framesPastDeadline",
       "value": 11
      },
      {
       "step": 13,
       "field": "framesPastDeadline",
       "value": 11
      },
      {
       "step": 11,
       "field": "framesDropped",
       "value": 35
      },
      {
       "step": 13,
       "field": "framesDropped",
       "value": 55
      },
      {
       "step": 13,
       "field": "framesSent",
       "value": 192
      },
      {
       "agg": "max",
       "field": "gameDataOnDeviceGb",
       "value": 0.0
      }
     ]
    }
   ]
  },
  {
   "id": "N3",
   "title": "Sharing a GPU",
   "core": false,
   "idea": {
    "standard": "One GPU can be cut into walled instances, and a pool of GPUs can be lent between teams. Both are ways to share, and they pay opposite prices: a wall cannot lend, and a loan can be called in.",
    "novice": "One graphics chip can be divided into separate walled-off parts, and a group of chips can be lent between teams. Both are ways of sharing. Each has its own cost, and this module shows both."
   },
   "prereqs": [],
   "background": {
    "standard": "A tenant is one user or team sharing hardware. Multi-Instance GPU (MIG) partitions one GPU in hardware into instances, each with its own slice of memory and of the compute units (SMs, streaming multiprocessors). Time-slicing is the alternative: every process takes turns on the whole GPU. Run:ai is a Kubernetes scheduler for a pool of GPUs: each project has a quota it is guaranteed, idle quota can be borrowed by interruptible (preemptible) work, and a checkpoint is a job's saved progress. The work units, demands and schedule in both twins are illustrative.",
    "novice": "A tenant is one of the users sharing a machine. MIG (Multi-Instance GPU) is NVIDIA's way of cutting one graphics chip into several smaller ones, each with its own memory and its own share of the chip, with walls between them. The other way to share is time-slicing: everyone takes turns on the whole chip. Run:ai is software that hands out a pool of chips to teams. Each team has a quota — a number of chips it is promised — and chips a team is not using can be lent to others. A checkpoint is a job saving its progress so it can pick up later. The amounts of work in both models are made-up examples."
   },
   "objectives": [
    {
     "standard": "Say what a MIG instance is isolated from, and what that isolation strands.",
     "novice": "Say what the walls between MIG parts protect, and what they waste."
    },
    {
     "standard": "Say what a quota guarantees in a shared pool, and who pays when a loan is reclaimed.",
     "novice": "Say what a team's quota promises, and who loses out when lent chips are taken back."
    },
    {
     "standard": "State what it means for a partition to become a pool: device for device, with unequal compute behind equal counts.",
     "novice": "Say how the two fit together: the cut-up chips become the pool the scheduler hands out."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaMIG",
     "port": 5282,
     "pageTitle": "NVIDIA Multi-Instance GPU Inside",
     "trace": "slice",
     "name": {
      "standard": "Multi-Instance GPU: one H100, four tenants",
      "novice": "MIG: one graphics chip cut into four"
     },
     "links": [
      {
       "kind": "tour",
       "id": "sliced-in-hardware",
       "label": "Guided tour, where the GPU is sliced in hardware",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "tour",
       "id": "cannot-borrow",
       "label": "Guided tour, at what an instance cannot borrow",
       "lockedLabel": "Guided tour, at the busy instance"
      },
      {
       "kind": "phase",
       "value": "saturate",
       "label": "Slice trace, as one tenant saturates its instance",
       "how": {
        "standard": "Each step shows two runs of the same demand: MIG, and time-slicing on the whole GPU. Read delivered, stranded and neighbours disturbed for both.",
        "novice": "Every step shows the same work done two ways: with MIG's walls, and with everyone taking turns. Compare how much work got done, how much went to waste, and how many neighbours were slowed."
       }
      }
     ]
    },
    {
     "twin": "NvidiaRunAI",
     "port": 5285,
     "pageTitle": "NVIDIA Run:ai Scheduling",
     "trace": "schedule",
     "name": {
      "standard": "Run:ai: one day on a pool of 32 GPUs",
      "novice": "Run:ai: one day sharing 32 chips between three teams"
     },
     "note": {
      "standard": "MIG's wall could not lend. A scheduler can: this twin has no walls inside a GPU, only quotas across a pool, and it lends idle quota to work that agrees to be interrupted. Watch what happens when the owner asks for it back.",
      "novice": "MIG's walls could not lend spare capacity. This model can: instead of walls it has promises. Each team is promised some chips, spare ones are lent out, and the borrower agrees it can be stopped. Watch what happens when the owner wants its chips back."
     },
     "links": [
      {
       "kind": "tour",
       "id": "borrowed-then-returned",
       "label": "Guided tour, where borrowed GPUs are returned",
       "lockedLabel": "Guided tour, as the owner asks",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "reclaim",
       "label": "Schedule trace, at the reclaim"
      }
     ]
    },
    {
     "twin": "compose",
     "port": 5221,
     "pageTitle": "Composition — coupled twins",
     "name": {
      "standard": "The two coupled: a partition becomes a pool",
      "novice": "The two joined up: the cut chips become the pool"
     },
     "chain": "partition-to-pool",
     "couplings": [
      "c9"
     ],
     "note": {
      "standard": "The compose app runs both engines at once and asserts an identity across the hand-off. Coupling c9 reads one MIG step, counts the instances it offers, multiplies by eight GPUs cut the same way, and hands the result to Run:ai as its pool; the seam then counts every device twice, once on each side. The preset chain is partition-to-pool.",
      "novice": "The compose app runs both models together and checks that nothing is lost or invented between them. The link called c9 takes the four parts one chip was cut into, multiplies by eight chips, and gives those 32 devices to the scheduler as its pool. Then it counts them on both sides. The saved chain for this is called partition-to-pool."
     },
     "links": [
      {
       "kind": "root",
       "label": "Compose, to open the chain by its title",
       "how": {
        "standard": "Pick the chain titled “A MIG partition becomes Run:ai's pool”, then read the seam table: devices offered equal devices allocated plus idle on every tick, to a tolerance of zero.",
        "novice": "Choose the chain called “A MIG partition becomes Run:ai's pool”. The table under it shows each hand-off: every device the first model offers is either in use or idle in the second, with none missing."
       }
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "One tenant's sweep asks for two and a half times what its MIG instance can deliver, while the three neighbouring instances sit partly idle. How much of the neighbours' idle capacity does the busy tenant get?",
     "novice": "One user's job wants two and a half times what its part of the chip can do. The three parts next door are partly idle. How much of that spare capacity does the busy user get?"
    },
    "options": [
     {
      "standard": "All of it, as it would under time-slicing",
      "novice": "All of it, as it would if everyone took turns"
     },
     {
      "standard": "An equal share of what is idle",
      "novice": "A fair share of whatever is spare"
     },
     {
      "standard": "None: it cannot cross the wall",
      "novice": "None: it cannot get past the wall"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "None. Idle capacity stranded reads 30% of the GPU while the sweep queues, and MIG delivers 490 units where time-slicing the same demand delivers 700. That is the wall's cost. Its purpose is in the other column: neighbours disturbed is 0 under MIG on every step, and 2 under time-slicing here, because five of the eight processes belong to one tenant and time is shared by process. NVIDIA documents the isolation of memory and compute per instance and the equal-share rule of time-slicing; the units of work and the demands are the twin's illustration.",
     "novice": "None. The model shows 30% of the chip sitting idle and unusable while the busy job waits, and the walled chip gets 490 units of work done where taking turns would get 700. That is what the walls cost. What they buy is in the other column: with walls, 0 neighbours are slowed down at every step; with turn-taking, 2 are, because the busy user's five programs each get a turn. The walls and the turn-taking rule are documented by NVIDIA; the amounts of work are examples."
    },
    "cite": [
     "NvidiaMIG/backend/tests/test_engine.py::test_stranded_capacity_is_computed_and_peaks_in_the_sweep",
     "NvidiaMIG/backend/tests/test_engine.py::test_no_neighbour_is_ever_disturbed_under_mig",
     "NvidiaMIG/backend/tests/test_engine.py::test_time_slicing_delivers_more_and_the_trace_says_so"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "The saturated instance then faults. What do the other three deliver, under MIG and under time-slicing?",
      "novice": "The overloaded part then crashes. What happens to the other three, with walls and without?"
     },
     "a": {
      "standard": "Under MIG they deliver exactly what they did before, 290 units between them, and neighbours disturbed stays 0; the fault frees no slices and the instance restarts inside its own walls. In the time-slicing column the same fault takes delivery to 0 and disturbs all 3. NVIDIA's guidance on which faults stay inside an instance is labelled A100-only; applying it to this H100 is the twin's reading.",
      "novice": "With walls, the other three carry on exactly as before — 290 units of work between them, 0 neighbours disturbed — and the crashed part restarts on its own. Without walls, the same crash stops everything: 0 work done and all 3 neighbours affected. NVIDIA's written guidance on this is for an older chip; applying it to this one is the model's reading."
     },
     "cite": [
      "NvidiaMIG/backend/tests/test_engine.py::test_the_neighbours_do_not_change_from_running_to_the_end",
      "NvidiaMIG/backend/tests/test_engine.py::test_the_counterfactual_does_disturb_neighbours",
      "NvidiaMIG/backend/tests/test_engine.py::test_a_fault_frees_no_slices"
     ]
    },
    {
     "q": {
      "standard": "Ten GPUs of one project's quota are on loan when it asks for eight of them back. How long does the owner wait, and what does the loan cost the borrower?",
      "novice": "Ten of one team's chips are on loan when that team asks for eight back. How long does it wait, and what does the borrower lose?"
     },
     "a": {
      "standard": "One minute, with one eviction. The borrower loses what it did since its last checkpoint: 25 minutes on 8 GPUs, 200 GPU-minutes. The guarantee is honoured and the borrower pays for it. Run:ai documents reclaim of over-quota GPUs and the return of the evicted workload to pending; the one-minute figure, the 45-minute checkpoint interval and the day's demand are the twin's.",
      "novice": "One minute, and one job is stopped. That job loses the work it did since it last saved: 25 minutes on 8 chips, counted as 200 GPU-minutes. The promise to the owner is kept, and the borrower pays for it. NVIDIA's documentation describes taking lent chips back this way; the exact times are examples."
     },
     "cite": [
      "NvidiaRunAI/backend/tests/test_engine.py::test_no_guarantee_is_violated",
      "NvidiaRunAI/backend/tests/test_engine.py::test_the_lost_work_is_the_time_since_the_last_checkpoint",
      "NvidiaRunAI/backend/tests/test_engine.py::test_there_is_exactly_one_eviction_and_it_is_the_reclaim"
     ]
    },
    {
     "q": {
      "standard": "Across the whole day, how many GPUs sit idle while a job that fits is waiting? What would a hard fence between projects do?",
      "novice": "Over the whole day, how many chips sit idle while a job that could use them waits? What if teams could never borrow?"
     },
     "a": {
      "standard": "Zero, on every step, and the test checks that something did wait so the zero means something. The counterfactual with fenced quotas and no borrowing leaves GPUs idle while jobs wait: that is MIG's stranding one level up, which lending removes at the price of the eviction above.",
      "novice": "Zero at every step — and the test makes sure some job really did wait, so the zero is not empty. If teams could never borrow, chips would sit idle while jobs waited, which is the same waste you saw inside the walled chip. Lending removes it, at the cost of the stopped job above."
     },
     "cite": [
      "NvidiaRunAI/backend/tests/test_engine.py::test_no_gpu_is_idle_while_a_job_that_fits_waits",
      "NvidiaRunAI/backend/tests/test_engine.py::test_something_did_wait_so_the_zero_means_something",
      "NvidiaRunAI/backend/tests/test_engine.py::test_the_fence_leaves_gpus_idle_while_jobs_wait"
     ]
    },
    {
     "q": {
      "standard": "Eight GPUs are each cut the way the MIG twin cuts one. How many devices does the scheduler receive, and are they equal?",
      "novice": "Eight chips are each cut into four the way the MIG model does it. How many devices does the scheduler get, and are they all the same size?"
     },
     "a": {
      "standard": "Thirty-two, which is the Run:ai twin's own pool, and the coupling asserts the count device for device on every tick. They are not equal compute: the partition is three instances of two SM slices and one of one, so a scheduler that counts devices is counting unequal things, and the chain says so rather than hiding it.",
      "novice": "32, which is exactly the pool the scheduler model uses, and the check counts them one by one at every step. They are not all the same size: three of each chip's four parts are twice as big as the fourth. So counting devices is not the same as counting computing power, and the app says so."
     },
     "cite": [
      "compose/tests/test_c9.py::test_the_partition_is_the_pool_device_for_device",
      "compose/tests/test_c9.py::test_equal_device_counts_are_not_equal_compute"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaMIG",
     "step": 5,
     "field": "idle_capacity_stranded_percent",
     "value": 30.0
    },
    {
     "twin": "NvidiaMIG",
     "step": 5,
     "field": "delivered_total",
     "value": 490
    },
    {
     "twin": "NvidiaMIG",
     "step": 5,
     "field": "cf_delivered_total",
     "value": 700
    },
    {
     "twin": "NvidiaMIG",
     "step": 5,
     "field": "neighbours_disturbed",
     "value": 0
    },
    {
     "twin": "NvidiaMIG",
     "step": 5,
     "field": "cf_neighbours_disturbed",
     "value": 2
    },
    {
     "twin": "NvidiaMIG",
     "step": 6,
     "field": "delivered_total",
     "value": 290
    },
    {
     "twin": "NvidiaMIG",
     "step": 6,
     "field": "cf_delivered_total",
     "value": 0
    },
    {
     "twin": "NvidiaMIG",
     "step": 6,
     "field": "neighbours_disturbed",
     "value": 0
    },
    {
     "twin": "NvidiaMIG",
     "step": 6,
     "field": "cf_neighbours_disturbed",
     "value": 3
    },
    {
     "twin": "NvidiaMIG",
     "step": 6,
     "field": "memory_slices_free",
     "value": 0
    },
    {
     "twin": "NvidiaMIG",
     "step": 8,
     "field": "sm_slices_allocated",
     "value": 7
    },
    {
     "twin": "NvidiaRunAI",
     "step": 0,
     "field": "pool_gpus",
     "value": 32
    },
    {
     "twin": "NvidiaRunAI",
     "step": 4,
     "field": "gpus_borrowed",
     "value": 10
    },
    {
     "twin": "NvidiaRunAI",
     "step": 5,
     "field": "gpus_terminating",
     "value": 8
    },
    {
     "twin": "NvidiaRunAI",
     "step": 6,
     "field": "owner_wait_minutes",
     "value": 1
    },
    {
     "twin": "NvidiaRunAI",
     "step": 6,
     "field": "evictions",
     "value": 1
    },
    {
     "twin": "NvidiaRunAI",
     "step": 6,
     "field": "lost_gpu_minutes",
     "value": 200
    },
    {
     "twin": "NvidiaRunAI",
     "step": 6,
     "field": "guarantees_violated",
     "value": 0
    },
    {
     "twin": "NvidiaRunAI",
     "step": 8,
     "field": "gpus_idle_while_jobs_wait",
     "value": 0
    },
    {
     "twin": "NvidiaRunAI",
     "step": 8,
     "field": "evictions",
     "value": 1
    }
   ],
   "lab": {
    "twin": "NvidiaRunAI",
    "port": 5285,
    "id": "guarantee-without-a-fence",
    "title": "A guarantee without a fence",
    "difficulty": 3,
    "label": "Open the lab: A guarantee without a fence",
    "goal": {
     "standard": "Start from quotas drawn around the morning's usage, where NLP has almost none and its afternoon request waits for hours. Give every project a guarantee it can use, with no GPU stranded, at most one eviction and little work lost.",
     "novice": "The starting shares leave the language team with almost nothing, so its big afternoon job waits for hours. Set shares that let every team get what it was promised within minutes, and keep down the work lost when processors are taken back."
    },
    "lever": {
     "standard": "The levers are the quotas, which decide who is entitled and who is the reclaim's victim, and the borrower's checkpoint interval, which decides what the eviction costs. The MIG twin in this module carries three graded labs of its own on the partition, under its Labs tab.",
     "novice": "Change the teams' shares, and how often the borrowing job saves its progress. The MIG model from this module has its own three labs too, under its Labs tab."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab and read its goal and constraints. Set the inputs in the panel, and the map and telemetry below replay your scenario through the same pure engine. Run and grade scores the trace: every constraint is measured from the run, not taken on trust, so an idle system cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Change the numbers in the panel, and the picture underneath replays what your settings do. Then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "NvidiaRunAI/backend/tests/test_labs.py::test_lab_invariants",
     "NvidiaRunAI/backend/tests/test_labs.py::test_lab_three_needs_the_quota_and_the_checkpoint"
    ]
   },
   "bridge": {
    "text": {
     "standard": "A slice or a borrowed GPU is only capacity. Something has to sit on it, accept requests and decide when to run them. The next module is that server.",
     "novice": "A share of a chip is just room to work. Something still has to take people's requests and run them on it. The next module is about that program, the server."
    },
    "next": "N4"
   },
   "failures": [
    {
     "twin": "NvidiaMIG",
     "port": 5282,
     "trace": "slice",
     "name": "MIG: an error the slices cannot contain",
     "scenario": "uncontained-memory-error",
     "at": {
      "kind": "phase",
      "value": "reset"
     },
     "label": "Uncontained-error trace, paused during the GPU reset",
     "q": {
      "standard": "MIG kept one tenant's fault inside its own instance. Now an instance logs a memory error the GPU cannot contain (Xid 95). NVIDIA's guidance with MIG enabled is to drain the other instances and reset the whole GPU. During the reset, how many of the three neighbours are disturbed, and how does that compare with the same GPU under time-slicing?",
      "novice": "Before, one customer's part of the graphics card crashed and the other three customers never noticed. Now the memory in one customer's part fails in a way the card cannot pin down, and the fix is to restart the whole card. How many of the three neighbours are affected, and is that any better than the simpler way of sharing a card by taking turns?"
     },
     "options": [
      "None: the instances are isolated in hardware",
      "All three, the same as time-slicing, but only once the reset begins",
      "All three, from the moment the error is logged"
     ],
     "answer": 1,
     "a": {
      "standard": "All three. A GPU reset is not sliced: during it deliveredTotal is 0 of the 440 units the four tenants were getting, and neighboursDisturbed reads 3, the same number time-slicing shows. The difference is when. At the step where the error is logged the MIG neighbours still deliver in full (0 disturbed, 290 units delivered in total) and are drained before the reset, while the time-sliced GPU has already disturbed all 3. Afterwards delivery returns to 440. The slice ledger never moves: 8 memory slices and 7 compute slices stay allocated throughout. Hardware isolation has an edge, and this is where it is. The drain-then-reset guidance is NVIDIA's; its table labels the entry for the A100, and applying it to the H100 drawn here is the twin's reading. Clock and workloads are illustrative.",
      "novice": "All three are stopped while the card restarts, exactly as they would be when sharing by taking turns. Restarting the card restarts everyone on it. What the dividing walls still buy is time: when the fault first shows, the three neighbours keep working at full speed and are allowed to finish what they were doing before the restart, where the take-turns card has already stopped all 3. After the restart everyone gets back what they had, and each customer still owns the same share of the card. So the walls hold against most faults but not all, and this is one they do not hold against. The advice to restart is NVIDIA's own, written for an older card; using it for this one is the model's reading."
     },
     "cite": [
      "NvidiaMIG/backend/tests/test_scenarios.py::test_the_whole_gpu_resets_and_all_four_tenants_are_counted",
      "NvidiaMIG/backend/tests/test_scenarios.py::test_isolation_has_an_edge_time_slicing_reads_the_same",
      "NvidiaMIG/backend/tests/test_scenarios.py::test_before_the_reset_only_the_faulting_instance_is_down",
      "NvidiaMIG/backend/tests/test_scenarios.py::test_the_slice_ledger_never_moves"
     ],
     "pins": [
      {
       "step": 2,
       "field": "neighboursDisturbed",
       "value": 3
      },
      {
       "step": 2,
       "field": "cfNeighboursDisturbed",
       "value": 3
      },
      {
       "step": 2,
       "field": "deliveredTotal",
       "value": 0
      },
      {
       "step": 0,
       "field": "deliveredTotal",
       "value": 440
      },
      {
       "step": 3,
       "field": "deliveredTotal",
       "value": 440
      },
      {
       "step": 1,
       "field": "neighboursDisturbed",
       "value": 0
      },
      {
       "step": 1,
       "field": "deliveredTotal",
       "value": 290
      },
      {
       "step": 1,
       "field": "cfNeighboursDisturbed",
       "value": 3
      },
      {
       "step": 2,
       "field": "memorySlicesAllocated",
       "value": 8
      },
      {
       "step": 2,
       "field": "smSlicesAllocated",
       "value": 7
      }
     ]
    },
    {
     "twin": "NvidiaRunAI",
     "port": 5285,
     "trace": "schedule",
     "name": "Run:ai: the job that cannot be interrupted asks to borrow",
     "scenario": "non-preemptible-over-quota",
     "at": {
      "kind": "phase",
      "value": "waits"
     },
     "label": "Non-preemptible trace, paused at 10:00 with the sweep pending",
     "q": {
      "standard": "Idle quota was lent to interruptible work and reclaimed within a minute. Now a team submits a sweep at a priority that makes it non-preemptible, and running it would take the team over its quota. At 10:00 there are 14 idle GPUs in the pool. Does the sweep start on them?",
      "novice": "The scheduler lends spare graphics chips to jobs it is allowed to interrupt, and takes them back when their owner asks. Now a team marks a job so that it can never be interrupted, and the job needs more chips than the team was promised. At 10:00 there are 14 chips sitting idle. Does the job get to use them?"
     },
     "options": [
      "Yes, and the quota's owner waits when it later asks for its GPUs back",
      "Yes, but the sweep is evicted when the owner asks",
      "No: it stays pending beside idle GPUs until it fits inside its team's quota"
     ],
     "answer": 2,
     "a": {
      "standard": "No. Run:ai lends idle quota only to work it can interrupt, because a loan it cannot recall is a guarantee it cannot keep. A non-preemptible workload may run only inside its project's deserved quota, so the sweep stays pending from 10:00 until 18:00, and gpusIdleWhileJobsWait reads 8 at 10:00 and again at 11:00: GPUs standing idle beside a job that wants them. An interruptible job borrows 2 GPUs in the meantime. Nobody else pays for the choice: evictions, lost GPU-minutes, owner wait and guarantees violated are 0 all day, and another team's in-quota request at 14:10 starts at once. The day ends at 18,520 useful GPU-minutes. The rule is in NVIDIA's documentation; that a team would submit a sweep this way, the pool and the times are illustrative. The outcome you might fear, an owner left waiting behind a borrower nobody can stop, cannot happen, and this is what the rule costs instead.",
      "novice": "No. The scheduler only lends spare chips to jobs it can stop, because a loan it cannot take back would break its promise to the chips' owner. A job that can never be interrupted may only use what its own team was promised. So this job waits from 10:00 until 18:00, and at 10:00 and 11:00 there are 8 idle chips beside it that it would have used. Meanwhile a job that can be interrupted borrows 2. Nobody else is hurt: no job is stopped, no team waits for chips it was promised. The rule comes from NVIDIA's documentation; the teams and the times are examples. The lesson is that marking a job as never to be interrupted is not free: it gives up the right to borrow."
     },
     "cite": [
      "NvidiaRunAI/backend/tests/test_scenarios.py::test_no_gpu_is_double_booked",
      "NvidiaRunAI/backend/tests/test_scenarios.py::test_a_non_preemptible_workload_never_holds_an_over_quota_gpu",
      "NvidiaRunAI/backend/tests/test_scenarios.py::test_the_sweep_waits_beside_idle_gpus_and_the_wait_is_measured",
      "NvidiaRunAI/backend/tests/test_scenarios.py::test_the_owner_never_waits_and_nothing_is_evicted"
     ],
     "pins": [
      {
       "step": 2,
       "field": "clock",
       "value": "10:00"
      },
      {
       "step": 2,
       "field": "gpusIdle",
       "value": 14
      },
      {
       "step": 2,
       "field": "gpusIdleWhileJobsWait",
       "value": 8
      },
      {
       "step": 2,
       "field": "jobsPending",
       "value": 1
      },
      {
       "step": 3,
       "field": "clock",
       "value": "11:00"
      },
      {
       "step": 3,
       "field": "gpusIdleWhileJobsWait",
       "value": 8
      },
      {
       "step": 3,
       "field": "gpusBorrowed",
       "value": 2
      },
      {
       "step": 4,
       "field": "clock",
       "value": "14:10"
      },
      {
       "step": 5,
       "field": "clock",
       "value": "18:00"
      },
      {
       "step": 4,
       "field": "jobsPending",
       "value": 1
      },
      {
       "step": 5,
       "field": "jobsPending",
       "value": 0
      },
      {
       "agg": "max",
       "field": "evictions",
       "value": 0
      },
      {
       "agg": "max",
       "field": "lostGpuMinutes",
       "value": 0
      },
      {
       "agg": "max",
       "field": "ownerWaitMinutes",
       "value": 0
      },
      {
       "agg": "max",
       "field": "guaranteesViolated",
       "value": 0
      },
      {
       "step": 6,
       "field": "usefulGpuMinutes",
       "value": 18520
      }
     ]
    }
   ]
  },
  {
   "id": "N4",
   "title": "Serving a model",
   "core": false,
   "idea": {
    "standard": "Between a model file and an answer sits a server. Two twins look at two of its decisions: when to run a request, and which build of the model to load. Each trades something one user would notice for something a fleet needs.",
    "novice": "Between an AI model and the answer it gives you sits a program called a server. Two models look at two choices it makes: when to run your request, and which version of the model to load. Each choice helps the many at some cost to the one."
   },
   "prereqs": [],
   "background": {
    "standard": "Inference is a trained model answering a request. Dynamo-Triton (formerly Triton Inference Server) runs models behind a network API; its dynamic batcher may hold a request for a configured delay so several can run as one batch, because a batch costs a fixed part plus a small part per request. NIM is a container that packages a model with a serving backend; a profile is one build of the model for particular hardware (precision such as FP8 or BF16, and how many GPUs it spans), and the manifest is the image's list of profiles. Readiness is the probe that says the container can serve. Timings, sizes and the arrival sequence in both twins are illustrative.",
    "novice": "Inference means a finished AI model answering a request. Triton (NVIDIA now calls it Dynamo-Triton) is a server program that runs models for many users at once. It can hold your request for a moment so that it can run several together, which is called batching; a batch of several costs barely more than one alone. NIM is a ready-made package containing a model and the software to serve it. A profile is one version of the model prepared for a particular kind of graphics chip, and the package carries a list of them. Ready means the package has finished starting and can answer. The times and sizes in both models are examples."
   },
   "objectives": [
    {
     "standard": "Say what a batching delay costs a lone request and what it buys a stream.",
     "novice": "Say what holding requests costs when you are alone, and what it buys when there is a crowd."
    },
    {
     "standard": "Say when a NIM container chooses its profile, what the choice downloads, and what the application sees of it.",
     "novice": "Say when the package picks which version of the model to use, and whether the app calling it has to change."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaTriton",
     "port": 5284,
     "pageTitle": "NVIDIA Dynamo-Triton",
     "trace": "batch",
     "name": {
      "standard": "Dynamo-Triton: one arrival sequence, batched and unbatched",
      "novice": "Triton: the same requests served two ways"
     },
     "links": [
      {
       "kind": "tour",
       "id": "waits-to-ride-together",
       "label": "Guided tour, where requests wait to ride together",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "tour",
       "id": "held-for-no-one",
       "label": "Guided tour, at the request held for no one",
       "lockedLabel": "Guided tour, at the lone request"
      },
      {
       "kind": "step",
       "value": 4,
       "expectPhase": "lone",
       "label": "Batch trace, at four lone requests",
       "how": {
        "standard": "Every step shows two copies of the same model fed the same arrivals: one with the dynamic batcher, one answering each request as it comes. Read the worst latency for both.",
        "novice": "Each step shows the same requests going to two copies of the server: one that batches and one that answers straight away. Compare the slowest answer for each."
       }
      }
     ]
    },
    {
     "twin": "NvidiaNIM",
     "port": 5283,
     "pageTitle": "NVIDIA NIM Inside",
     "trace": "startup",
     "name": {
      "standard": "NIM: one container from docker run to ready, on two hosts",
      "novice": "NIM: starting the same package on two different machines"
     },
     "note": {
      "standard": "Triton decided when to run. Before any of that, something decided what to run: which build of the weights fits the GPUs it has been given. This twin follows that decision through one container's startup, a restart, and a move to different hardware.",
      "novice": "Triton decided when to run your request. Before that, something had to decide which version of the model to load for the chips it has. This model follows that choice through starting up, restarting, and moving to a different machine."
     },
     "links": [
      {
       "kind": "tour",
       "id": "profile-chosen-at-startup",
       "label": "Guided tour, where the profile is chosen at startup",
       "lockedLabel": "Guided tour, as the container starts",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "select",
       "label": "Startup trace, at the selection"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "The batcher is set to hold a request for up to 2 ms so that others can join its batch. One request arrives with nothing behind it. Compared with a server that runs each request the moment it arrives, the batching server answers it…",
     "novice": "The server is set to hold a request for up to 2 ms in case others arrive to share the ride. One request arrives all alone. Compared with a server that starts at once, the batching server answers it…"
    },
    "options": [
     {
      "standard": "Sooner: a batch of one is cheap",
      "novice": "Sooner"
     },
     {
      "standard": "At the same time: with no companions it is sent at once",
      "novice": "At the same time: with nobody else there, it goes straight away"
     },
     {
      "standard": "Later, by the whole delay",
      "novice": "Later, by the full 2 ms"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "Later, by exactly the delay: 4.5 ms batched against 2.5 ms unbatched. The batcher cannot know no one is coming, so it holds the request for the full 2 ms and then sends a batch of one. The hold never exceeds the configured delay — that counter reads 0 on every step — and nothing is dropped. Triton's documentation describes the delay and that a batch is sent as it stands when the delay expires. The cost model, every timing, the arrival sequence and reporting the batcher's hold separately from queue wait are the twin's.",
     "novice": "Later, by exactly the 2 ms: 4.5 ms with batching against 2.5 ms without. The server cannot know that nobody else is coming, so it waits the full time and then runs your request alone. It never holds a request longer than its setting — that counter reads 0 throughout — and no request is thrown away. The waiting rule is in Triton's documentation; the timings are examples."
    },
    "cite": [
     "NvidiaTriton/backend/tests/test_engine.py::test_the_lone_request_is_slower_batched_by_exactly_the_delay",
     "NvidiaTriton/backend/tests/test_engine.py::test_the_batcher_never_holds_a_request_past_the_delay"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Then why batch? Follow the stream of a thousand requests a second, and the end of the run.",
      "novice": "So why batch at all? Look at what happens when a thousand requests a second arrive."
     },
     "a": {
      "standard": "Because one at a time cannot keep up. When the stream has been answered by the batched copy, 7 ms at worst, 27 requests are still queued on the unbatched one. By the end all 68 requests are answered on both, none dropped, with a worst latency of 12 ms batched against 73 ms unbatched. The lone request's 2 ms is the price of that.",
      "novice": "Because answering one at a time falls behind. When the batching server has answered the whole stream, slowest answer 7 ms, the other one still has 27 requests waiting. At the end both have answered all 68 with none lost, but the slowest answer was 12 ms with batching and 73 ms without. The 2 ms the lone request paid buys that."
     },
     "cite": [
      "NvidiaTriton/backend/tests/test_engine.py::test_batching_keeps_up_where_one_at_a_time_cannot",
      "NvidiaTriton/backend/tests/test_engine.py::test_nothing_is_dropped_on_any_step",
      "NvidiaTriton/backend/tests/test_engine.py::test_the_final_ledger"
     ]
    },
    {
     "q": {
      "standard": "When does a NIM container choose its profile, and what does the application have to change when the same image lands on different GPUs?",
      "novice": "When does the package pick which version of the model to run? And what does the app have to change when the same package is started on different chips?"
     },
     "a": {
      "standard": "At startup, after it has seen the GPUs. On one 80 GB GPU it selects an FP8 single-GPU profile and downloads 30 GB; on two 48 GB GPUs the same image selects a BF16 two-GPU profile and downloads 60 GB. Application code changes reads 0: the request is the same URL and model name. Selection after hardware detection, the four-term memory estimate and the selected profile deciding what is downloaded are NVIDIA's documentation. The sizes are illustrative, taking the first fitting profile in manifest order is the twin's reading, and in the current release the estimate guides preference without excluding a compatible fallback.",
      "novice": "When it starts, after it has looked at the chips it was given. On one large chip it picks a compact version and downloads 30 GB. On two smaller chips the same package picks a different version and downloads 60 GB. The app changes nothing — that counter reads 0 — because it sends the same request either way. Choosing after looking at the hardware is in NVIDIA's documentation. The sizes are examples, and the exact tie-breaking rule is the model's own reading."
     },
     "cite": [
      "NvidiaNIM/backend/tests/test_engine.py::test_nothing_is_selected_before_the_gpus_are_detected",
      "NvidiaNIM/backend/tests/test_engine.py::test_the_same_image_selects_a_different_profile_on_different_gpus",
      "NvidiaNIM/backend/tests/test_engine.py::test_application_code_changes_is_zero_on_every_step"
     ]
    },
    {
     "q": {
      "standard": "The container is restarted on the same host. How much is downloaded, and how long until it is ready?",
      "novice": "The package is restarted on the same machine. How much does it download again, and how long until it is ready?"
     },
     "a": {
      "standard": "Nothing: 30 GB is served from the host cache and the container is ready in 39 seconds against 279 on the first start. The image carries a manifest and no weights, so the long stage is the download, paid once per host and profile. Without the mounted cache volume the restart downloads it all again, which the twin's counterfactual test shows.",
      "novice": "Nothing. The 30 GB is already saved on the machine, so it is ready in 39 seconds instead of the 279 the first start took. The package itself contains no model, only the list of versions, so the slow part is the download, and it happens once per machine. If the saved copy were not kept, a restart would download everything again."
     },
     "cite": [
      "NvidiaNIM/backend/tests/test_engine.py::test_bytes_downloaded_on_restart_is_zero_on_every_step",
      "NvidiaNIM/backend/tests/test_engine.py::test_counterfactual_without_the_mounted_volume_the_restart_downloads_it_all"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaTriton",
     "step": 4,
     "field": "phase",
     "value": "lone"
    },
    {
     "twin": "NvidiaTriton",
     "step": 4,
     "field": "max_latency_us",
     "value": 4500
    },
    {
     "twin": "NvidiaTriton",
     "step": 4,
     "field": "single_max_latency_us",
     "value": 2500
    },
    {
     "twin": "NvidiaTriton",
     "step": 4,
     "field": "max_batcher_hold_us",
     "value": 2000
    },
    {
     "twin": "NvidiaTriton",
     "step": 4,
     "field": "max_queue_delay_exceeded",
     "value": 0
    },
    {
     "twin": "NvidiaTriton",
     "step": 7,
     "field": "max_latency_us",
     "value": 7000
    },
    {
     "twin": "NvidiaTriton",
     "step": 7,
     "field": "single_queued",
     "value": 27
    },
    {
     "twin": "NvidiaTriton",
     "step": 12,
     "field": "served",
     "value": 68
    },
    {
     "twin": "NvidiaTriton",
     "step": 12,
     "field": "single_served",
     "value": 68
    },
    {
     "twin": "NvidiaTriton",
     "step": 12,
     "field": "requests_dropped",
     "value": 0
    },
    {
     "twin": "NvidiaTriton",
     "step": 12,
     "field": "max_latency_us",
     "value": 12000
    },
    {
     "twin": "NvidiaTriton",
     "step": 12,
     "field": "single_max_latency_us",
     "value": 73000
    },
    {
     "twin": "NvidiaNIM",
     "step": 2,
     "field": "selected_profile",
     "value": ""
    },
    {
     "twin": "NvidiaNIM",
     "step": 3,
     "field": "selected_profile",
     "value": "vllm-fp8-tp1-pp1"
    },
    {
     "twin": "NvidiaNIM",
     "step": 3,
     "field": "gpu_memory_gb_each",
     "value": 80
    },
    {
     "twin": "NvidiaNIM",
     "step": 4,
     "field": "downloaded_this_start_gb",
     "value": 30
    },
    {
     "twin": "NvidiaNIM",
     "step": 6,
     "field": "seconds_to_ready",
     "value": 279.0
    },
    {
     "twin": "NvidiaNIM",
     "step": 8,
     "field": "downloaded_this_start_gb",
     "value": 0
    },
    {
     "twin": "NvidiaNIM",
     "step": 8,
     "field": "served_from_cache_gb",
     "value": 30
    },
    {
     "twin": "NvidiaNIM",
     "step": 8,
     "field": "seconds_to_ready",
     "value": 39.0
    },
    {
     "twin": "NvidiaNIM",
     "step": 9,
     "field": "selected_profile",
     "value": "vllm-bf16-tp2-pp1"
    },
    {
     "twin": "NvidiaNIM",
     "step": 9,
     "field": "gpu_count",
     "value": 2
    },
    {
     "twin": "NvidiaNIM",
     "step": 9,
     "field": "gpu_memory_gb_each",
     "value": 48
    },
    {
     "twin": "NvidiaNIM",
     "step": 9,
     "field": "downloaded_this_start_gb",
     "value": 60
    },
    {
     "twin": "NvidiaNIM",
     "step": 10,
     "field": "application_code_changes",
     "value": 0
    }
   ],
   "lab": {
    "twin": "NvidiaTriton",
    "port": 5284,
    "id": "spare-the-lone-request",
    "title": "Spare the lone request",
    "difficulty": 2,
    "label": "Open the lab: Spare the lone request",
    "goal": {
     "standard": "Start from the configuration this module played. It serves the stream well and makes every lone request wait out the queue delay. Bring the lone requests' latency down while the stream and the burst stay fast and every request is still answered.",
     "novice": "Begin with the settings you just watched. They cope with steady traffic, but a request that arrives by itself is held back to wait for company that never comes. Change the settings so the lonely requests are answered quickly, without slowing the steady flow or the sudden crowd, and without turning anything away."
    },
    "lever": {
     "standard": "The levers are the queue delay, which a lone request pays in full, and the batch limit, which decides how much of a burst leaves in one execution.",
     "novice": "The things to change are how long a request may be held back, and how many requests may share one run of the model."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab and read its goal and constraints. Set the inputs in the panel, and the map and telemetry below replay your scenario through the same pure engine. Run and grade scores the trace: every constraint is measured from the run, not taken on trust, so an idle system cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Change the numbers in the panel, and the picture underneath replays what your settings do. Then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "NvidiaTriton/backend/tests/test_labs.py::test_lab_invariants",
     "NvidiaTriton/backend/tests/test_labs.py::test_lab_two_turns_on_the_delay_and_the_batch_limit"
    ]
   },
   "bridge": {
    "text": {
     "standard": "A served model answers questions. A simulated factory is a different kind of workload: not one model and many callers, but one scene and many authors. The next module is how they share a scene without overwriting each other.",
     "novice": "A model that answers questions is one kind of job. Building a digital copy of a factory is another: many people and tools working on one scene. The next module is how they share it without wrecking each other's work."
    },
    "next": "N5"
   },
   "failures": [
    {
     "twin": "NvidiaTriton",
     "port": 5284,
     "trace": "batch",
     "name": "Dynamo-Triton: the queue overflows",
     "scenario": "queue-overflows",
     "at": {
      "kind": "phase",
      "value": "overflow"
     },
     "label": "Queue-overflow trace, paused at the first rejection",
     "q": {
      "standard": "The queue is given a limit: at most 16 requests may wait. A surge of 96 requests arrives faster than the model can answer. Two copies of the model sit behind the same limit, one with the dynamic batcher and one answering each request alone. Which rejects more, and is any admitted request held by the batcher past its delay of 2,000 µs?",
      "novice": "The server is told that at most 16 requests may wait in line; any more are turned away. Then 96 requests arrive faster than the model can answer them. One copy of the server runs requests together in batches, and one answers each request alone. Which copy turns more people away?"
     },
     "options": [
      "The batcher rejects more, because holding requests fills the queue",
      "They reject the same number, because the limit is the same",
      "Batching off rejects about three times as many, and no admitted request is held past the delay"
     ],
     "answer": 2,
     "a": {
      "standard": "Batching off rejects far more: 61 of the 96, against 19 with the dynamic batcher, which answers 77 where the unbatched copy answers 35. A batch clears several queue places at once, so the same limit of 16 overflows later and less often; under batching the first rejection comes only after 38 arrivals. The rejections are a row in the ledger, so arrived equals served plus executing plus queued plus rejected on every step. The delay promise is kept for everyone who got in: maxQueueDelayExceeded is 0, the longest deliberate hold is 2,000 µs, and the longest any admitted request waited in the queue is 11,500 µs. A bounded queue turns unbounded waiting into counted refusals, and batching decides how many. The queue limit and immediate rejection are documented Triton settings; the limit of 16, the surge and every timing are illustrative.",
      "novice": "The copy that answers one request at a time turns away far more: 61 of the 96, against 19 for the copy that batches. Running several requests together empties several places in the line at once, so the line fills up later and less often. The batching copy answers 77 people and the other answers 35. Everyone turned away is counted, so the numbers always add up to the 96 who arrived. And nobody who got in was held back on purpose for longer than the short delay the server is allowed. A limit on the line means some people are refused quickly so that nobody waits for ever. The limit is a real Triton setting; the numbers here are examples."
     },
     "cite": [
      "NvidiaTriton/backend/tests/test_scenarios.py::test_the_ledger_closes_on_every_step_with_the_rejections_as_a_row",
      "NvidiaTriton/backend/tests/test_scenarios.py::test_rejections_are_counted_two_ways_that_agree",
      "NvidiaTriton/backend/tests/test_scenarios.py::test_no_admitted_request_is_held_past_the_delay",
      "NvidiaTriton/backend/tests/test_scenarios.py::test_the_limit_bounds_the_wait_of_every_admitted_request",
      "NvidiaTriton/backend/tests/test_scenarios.py::test_the_rejections_are_the_queue_limits_doing"
     ],
     "pins": [
      {
       "step": 0,
       "field": "queueLimit",
       "value": 16
      },
      {
       "step": 6,
       "field": "arrived",
       "value": 96
      },
      {
       "step": 6,
       "field": "requestsDropped",
       "value": 19
      },
      {
       "step": 6,
       "field": "singleRequestsDropped",
       "value": 61
      },
      {
       "step": 6,
       "field": "served",
       "value": 77
      },
      {
       "step": 6,
       "field": "singleServed",
       "value": 35
      },
      {
       "step": 3,
       "field": "requestsDropped",
       "value": 1
      },
      {
       "step": 3,
       "field": "arrived",
       "value": 38
      },
      {
       "agg": "max",
       "field": "maxQueueDelayExceeded",
       "value": 0
      },
      {
       "step": 6,
       "field": "maxBatcherHoldUs",
       "value": 2000
      },
      {
       "step": 6,
       "field": "maxQueueWaitUs",
       "value": 11500
      }
     ]
    },
    {
     "twin": "NvidiaNIM",
     "port": 5283,
     "trace": "startup",
     "name": "NIM: no profile fits the host",
     "scenario": "no-profile-fits",
     "at": {
      "kind": "phase",
      "value": "failed"
     },
     "label": "No-profile trace, paused where the container has failed to load",
     "q": {
      "standard": "The container starts on a host with 1 GPU of 40 GB. No profile in the manifest has a memory estimate that fits. Does it download anything, and what do its two health probes, live and ready, answer?",
      "novice": "The package starts on a machine with 1 graphics chip that has 40 GB of memory. None of the versions of the model on its list is expected to fit. Does it download anything? And when asked \"are you alive?\" and \"are you ready?\", what does it say?"
     },
     "options": [
      "It downloads nothing and exits",
      "It downloads a fallback profile, fails to load it, and stays live but never ready",
      "It downloads a fallback profile and serves it slowly"
     ],
     "answer": 1,
     "a": {
      "standard": "It downloads, and it never becomes ready. 0 profiles fit, and this NIM version treats a predicted shortfall as a warning, so it selects the one-GPU FP8 fallback (vllm-fp8-tp1-pp1), whose estimate is 54 GB against 40, a shortfall of 14. It downloads the profile's 30 GB, the backend fails to load it, and ready is false on every step while live answers true. 0 requests are served. A restart fails the same way, for 2 backend failures in all, but downloads nothing: the 30 GB come from the host cache and bytesDownloadedOnRestart stays 0. For an operator the point is that live and ready are different questions: a container can be healthy enough never to be restarted and still never serve. The warn-and-try behaviour is documented for NIM 2.1.6; which fallback is tried, the failure after the weights arrive, the restart and every gigabyte are the twin's reading.",
      "novice": "It downloads 30 GB anyway and never becomes ready. This version of the package warns that the model looks too big, 54 GB against the chip's 40, and then tries regardless. The model fails to load. From then on the package answers \"yes\" to \"are you alive?\" and \"no\" to \"are you ready?\", and it answers no requests at all. Restarting it does not help, though the restart does not download the 30 GB a second time: it finds them already saved on the machine. The lesson is that alive and ready are two different questions, and a package can stay alive for ever without doing any work. That the package warns and tries is documented by NVIDIA; the rest is this model's reading."
     },
     "cite": [
      "NvidiaNIM/backend/tests/test_scenarios.py::test_the_container_never_reports_ready_and_serves_nothing",
      "NvidiaNIM/backend/tests/test_scenarios.py::test_a_fallback_is_taken_with_a_shortfall_and_not_refused",
      "NvidiaNIM/backend/tests/test_scenarios.py::test_the_fallback_is_downloaded_once_and_counted",
      "NvidiaNIM/backend/tests/test_scenarios.py::test_the_restart_downloads_nothing_and_that_zero_is_computed",
      "NvidiaNIM/backend/tests/test_scenarios.py::test_liveness_answers_while_readiness_never_does"
     ],
     "pins": [
      {
       "step": 3,
       "field": "gpuCount",
       "value": 1
      },
      {
       "step": 3,
       "field": "gpuMemoryGbEach",
       "value": 40
      },
      {
       "step": 3,
       "field": "profilesCompatible",
       "value": 0
      },
      {
       "step": 3,
       "field": "selectedProfile",
       "value": "vllm-fp8-tp1-pp1"
      },
      {
       "step": 3,
       "field": "estimatedGbNeeded",
       "value": 54.0
      },
      {
       "step": 3,
       "field": "memoryShortfallGb",
       "value": 14.0
      },
      {
       "step": 4,
       "field": "downloadedThisStartGb",
       "value": 30
      },
      {
       "step": 7,
       "field": "downloadedTotalGb",
       "value": 30
      },
      {
       "step": 7,
       "field": "servedFromCacheGb",
       "value": 30
      },
      {
       "agg": "max",
       "field": "bytesDownloadedOnRestart",
       "value": 0
      },
      {
       "agg": "max",
       "field": "ready",
       "value": false
      },
      {
       "step": 6,
       "field": "live",
       "value": true
      },
      {
       "step": 7,
       "field": "requestsServed",
       "value": 0
      },
      {
       "step": 7,
       "field": "backendFailures",
       "value": 2
      }
     ]
    }
   ]
  },
  {
   "id": "N5",
   "title": "One scene, many authors",
   "core": false,
   "idea": {
    "standard": "A simulated factory is written by several tools at once. OpenUSD lets each keep its own file and still yields one scene, so the question that matters is what happens when two files disagree.",
    "novice": "A digital copy of a factory is built by several programs at once, each saving its own file. A format called OpenUSD puts the files together into one scene. This module asks what happens when two files say different things."
   },
   "prereqs": [],
   "background": {
    "standard": "OpenUSD (Universal Scene Description) is the scene format NVIDIA Omniverse is built on. A layer is one file of opinions, an opinion being a value some author gives an attribute. A stage is the scene composed from a stack of layers; a sublayer nearer the top of the stack is stronger, and a reference pulls another file's contents in at a weaker strength than local opinions. Muting a layer leaves the file alone and removes it from composition. The scene here is a robot with a speed limit and a mass, and its values are the twin's. The Omniverse libraries the twin names were still pre-release when it was last verified.",
    "novice": "OpenUSD is a file format for 3D scenes, and NVIDIA's Omniverse tools are built on it. Each program saves its part as a layer, which is just a file. A layer holds opinions: it says what value something should have, such as a robot's top speed. The stage is the finished scene you get by stacking the layers; files higher in the stack are stronger and win a disagreement. Muting a layer means leaving the file where it is but ignoring it. The scene here is one robot with a speed limit and a weight, and the values are made up."
   },
   "objectives": [
    {
     "standard": "Say how a composed value is chosen among several opinions, and what happens to the weaker ones.",
     "novice": "Say how the scene picks one value when files disagree, and what happens to the values that lose."
    },
    {
     "standard": "Say what composition costs, and why an override can be undone without writing anything.",
     "novice": "Say what this way of working costs, and why a change can be undone without touching any file."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaOmniverse",
     "port": 5286,
     "pageTitle": "NVIDIA Omniverse Inside",
     "trace": "compose",
     "name": {
      "standard": "Omniverse: one OpenUSD stage from four layers",
      "novice": "Omniverse: one scene built from four files"
     },
     "links": [
      {
       "kind": "tour",
       "id": "stronger-opinion-wins",
       "label": "Guided tour, where the stronger opinion wins",
       "lockedLabel": "Guided tour, where the override joins the stage",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "resolve",
       "label": "Composition trace, as the override joins the stack",
       "how": {
        "standard": "The link counts steps from zero; the twin's own panel counts from one, and so do the answers below.",
        "novice": "The model counts its steps from one, and the answers below use the numbers on its screen."
       }
      },
      {
       "kind": "phase",
       "value": "mute",
       "label": "Composition trace, with the override muted"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "The CAD layer says the robot's speed limit is 2.0, the simulation layer says 1.5, and a reviewer adds a layer that says 0.5 and is listed strongest. After the stage recomposes, what do the CAD and simulation files contain?",
     "novice": "The design file says the robot's top speed is 2.0. The simulation file says 1.5. A reviewer adds a file that says 0.5 and puts it on top. Once the scene is rebuilt, what do the design and simulation files say?"
    },
    "options": [
     {
      "standard": "Both are rewritten to 0.5",
      "novice": "Both are changed to 0.5"
     },
     {
      "standard": "Their weaker values are removed",
      "novice": "Their values are deleted"
     },
     {
      "standard": "What they did before: 2.0 and 1.5",
      "novice": "The same as before: 2.0 and 1.5"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "What they did before. The composed speed limit reads 0.5 and the winning layer is the review layer, but source layers modified by others reads 0 on every step: the weaker opinions are shadowed, not removed, and the two files are byte-identical across the override. The stage is an answer computed when it is read, and no file holds it. That local opinions beat referenced ones and stronger sublayers beat weaker is OpenUSD's documented strength ordering (LIVERPS); the scene and its values are the twin's.",
     "novice": "Exactly what they said before. The scene now reads 0.5 and the reviewer's file is the winner, but the counter for files changed by somebody else reads 0 at every step. The losing values are hidden, not erased, and the two files are identical to how they were. The scene is worked out fresh each time it is read; no single file contains it. The rule for which file wins is OpenUSD's own documented rule; the robot and its numbers are examples."
    },
    "cite": [
     "NvidiaOmniverse/backend/tests/test_engine.py::test_nobody_modifies_anybodys_file",
     "NvidiaOmniverse/backend/tests/test_engine.py::test_the_weaker_files_are_byte_identical_across_the_override",
     "NvidiaOmniverse/backend/tests/test_engine.py::test_the_stronger_opinion_wins"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "The reviewer's layer is muted. What does the speed limit read, and what was written to bring that about?",
      "novice": "The reviewer's file is muted. What does the top speed read now, and which files were changed to do it?"
     },
     "a": {
      "standard": "It reads 1.5 again, the simulation layer's opinion, and nothing was written: the override was never destructive, so removing it from the stack restores the earlier answer. In OpenUSD muting is a property of the stage and is stored in no layer. Omniverse Kit's global muteness scope does persist mute state, in the root layer's custom data, and the twin says so.",
      "novice": "It goes back to 1.5, the simulation file's value, and no file was changed. Because the reviewer's file never overwrote anything, ignoring it brings the old answer straight back. In plain OpenUSD the muting is not saved in any file; one of NVIDIA's tools can save it in the top file, and the model says so."
     },
     "cite": [
      "NvidiaOmniverse/backend/tests/test_engine.py::test_muting_restores_the_earlier_value_and_writes_nothing"
     ]
    },
    {
     "q": {
      "standard": "What does this arrangement cost, and where does the trace dwell?",
      "novice": "What is the price of working this way, and which stage takes longest?"
     },
     "a": {
      "standard": "Composition. Because the answer is in no one file, the resolver consults every opinion at every layer site: 32 considered once the override joins, against 25 a step earlier, to resolve the same 7 values. It is the longest stage, and it grows with every layer added. The counts are exact for this small scene and say nothing about a real stage's timings.",
      "novice": "Putting the scene together. Since no one file has the answer, the software has to look through every file for every value: 32 look-ups once the reviewer's file is added, up from 25, to settle the same 7 values. It is the longest stage, and it gets longer with every file added. These counts are exact for this tiny scene only."
     },
     "cite": [
      "NvidiaOmniverse/backend/tests/test_engine.py::test_composition_is_the_unique_longest_stage",
      "NvidiaOmniverse/backend/tests/test_engine.py::test_every_opinion_is_accounted_for"
     ]
    },
    {
     "q": {
      "standard": "The CAD tool re-exports the robot with a new mass, beneath everyone else's layers. What changes on the stage?",
      "novice": "The design program saves the robot again with a new weight, underneath everybody else's files. What changes in the scene?"
     },
     "a": {
      "standard": "The mass, from 250 to 262 kg, because nobody stronger has an opinion about it. The speed limit stays at 1.5 because somebody stronger does. A change beneath flows through wherever it is not overridden, and file conversions between tools still reads 0: the tools exchange layers, not exports of each other's formats, after the one export into USD.",
      "novice": "The weight, from 250 to 262 kg, because no stronger file says anything about weight. The top speed stays at 1.5, because a stronger file does. A change underneath shows through wherever nobody has overridden it. And no file was converted from one program's format to another's along the way — that counter reads 0 — after the first save into this format."
     },
     "cite": [
      "NvidiaOmniverse/backend/tests/test_engine.py::test_a_change_beneath_flows_through_where_nobody_overrides",
      "NvidiaOmniverse/backend/tests/test_engine.py::test_no_tool_reads_a_layer_in_another_format"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaOmniverse",
     "step": 3,
     "field": "composed_max_speed",
     "value": 2.0
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 4,
     "field": "composed_max_speed",
     "value": 1.5
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 6,
     "field": "composed_max_speed",
     "value": 0.5
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 6,
     "field": "winning_layer",
     "value": "layer-review"
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 6,
     "field": "source_layers_modified_by_others",
     "value": 0
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 6,
     "field": "opinions_considered",
     "value": 32
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 5,
     "field": "opinions_considered",
     "value": 25
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 6,
     "field": "values_resolved",
     "value": 7
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 7,
     "field": "composed_max_speed",
     "value": 1.5
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 7,
     "field": "winning_layer",
     "value": "layer-sim"
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 7,
     "field": "composed_mass_kg",
     "value": 250.0
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 8,
     "field": "composed_mass_kg",
     "value": 262.0
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 8,
     "field": "composed_max_speed",
     "value": 1.5
    },
    {
     "twin": "NvidiaOmniverse",
     "step": 8,
     "field": "file_conversions",
     "value": 0
    }
   ],
   "bridge": {
    "text": {
     "standard": "The robot in that scene is simulated. A real one cannot wait for a datacenter to answer, and something has to stop it when its software does not. The next module puts the computer on the machine.",
     "novice": "That robot was only a simulation. A real robot cannot wait for a faraway computer to tell it what to do, and something has to stop it if its software freezes. The next module puts the computer on the machine itself."
    },
    "next": "N6"
   },
   "failures": [
    {
     "twin": "NvidiaOmniverse",
     "port": 5286,
     "trace": "compose",
     "name": "Omniverse: a reference to a file that moved",
     "scenario": "broken-reference",
     "at": {
      "kind": "phase",
      "value": "missing"
     },
     "label": "Broken-reference trace, paused with robot.usd missing",
     "q": {
      "standard": "The CAD engineer moves robot.usd, so the reference to it in the layout layer now points at nothing. Nobody has touched the other layers. What does the stage do when it is next opened?",
      "novice": "One engineer moves the robot's file to a different folder. The layout file still points at the old place, where there is now nothing. Nobody has touched the other files. What happens when someone opens the shared scene?"
     },
     "options": [
      "It refuses to open until the reference is fixed",
      "It opens without the asset, counts the error, and keeps every opinion the other layers hold",
      "It opens, and the layout tool rewrites the reference to the file's last known location"
     ],
     "answer": 1,
     "a": {
      "standard": "It composes without the asset. The stage opens with 4 prims of 5 and 5 resolved values of 7, and unresolvedReferences reads 1. What only the missing file said is gone: the composed mass, 250 kg on the whole stage, is unresolved. What another layer said survives: the speed limit is still 1.5, because that opinion lives in the simulation layer and never depended on the file. Nobody repairs the hole by editing someone else's file, so sourceLayersModifiedByOthers is 0 on every step. When the owner puts the file back the count returns to 0 and the mass returns with it. A scene made of opinions degrades by losing opinions, not by failing whole. OpenUSD documents the composition error for an invalid asset path; that the rest of the stage composes is how OpenUSD is generally described and what this twin's resolver does, and how Omniverse applications display the error is not modelled.",
      "novice": "The scene still opens, with 4 of its 5 objects. The hole is counted as 1 error. Anything only the missing file knew is gone for now, such as the robot's weight. Anything another file said is still there: the robot's speed limit is kept, because it was written in a different file. And nobody rewrites someone else's file to hide the problem. When the engineer puts the file back, everything returns. A scene built from many people's files loses only what the missing file said, and the rest carries on. The error itself is part of the published OpenUSD standard; how NVIDIA's own apps show it on screen is not part of this model."
     },
     "cite": [
      "NvidiaOmniverse/backend/tests/test_scenarios.py::test_the_stage_composes_without_the_missing_file",
      "NvidiaOmniverse/backend/tests/test_scenarios.py::test_the_unresolved_reference_is_counted_from_the_layers",
      "NvidiaOmniverse/backend/tests/test_scenarios.py::test_no_weaker_file_is_rewritten",
      "NvidiaOmniverse/backend/tests/test_scenarios.py::test_what_only_the_missing_file_said_is_gone_and_nothing_else"
     ],
     "pins": [
      {
       "step": 1,
       "field": "unresolvedReferences",
       "value": 1
      },
      {
       "step": 1,
       "field": "primsOnStage",
       "value": 4
      },
      {
       "step": 0,
       "field": "primsOnStage",
       "value": 5
      },
      {
       "step": 1,
       "field": "valuesResolved",
       "value": 5
      },
      {
       "step": 0,
       "field": "valuesResolved",
       "value": 7
      },
      {
       "step": 0,
       "field": "composedMassKg",
       "value": 250.0
      },
      {
       "step": 1,
       "field": "composedMassKg",
       "value": null
      },
      {
       "step": 3,
       "field": "composedMassKg",
       "value": 250.0
      },
      {
       "step": 1,
       "field": "composedMaxSpeed",
       "value": 1.5
      },
      {
       "agg": "max",
       "field": "sourceLayersModifiedByOthers",
       "value": 0
      },
      {
       "step": 3,
       "field": "unresolvedReferences",
       "value": 0
      }
     ]
    }
   ]
  },
  {
   "id": "N6",
   "title": "The loop closes on the machine, safely",
   "core": false,
   "idea": {
    "standard": "A robot, a surgical display and a car act on a deadline. Four twins show what running the model on the machine buys, what a power budget decides, and what has to keep working when the model does not.",
    "novice": "A robot, a hospital screen and a car all have to act on time. Four models show why the AI runs on the machine itself, what a power limit decides, and what must still work when the AI stops."
   },
   "prereqs": [],
   "background": {
    "standard": "A control loop reads sensors, decides and commands actuators once per period; missing the period is a missed deadline. A vision-language-action model (VLA) is the kind of model that turns camera frames and an instruction into joint targets, here in two parts, a backbone and an action head. Jetson is NVIDIA's embedded module family: AGX Thor for robots, Orin Nano Super as a 25 W developer kit whose power mode is a table of clock and core limits. IGX is the industrial and medical variant with a safety island, a part of the chip that runs apart from the AI stack, and a separate safety microcontroller; a heartbeat is the periodic signal a watcher expects. DRIVE Hyperion is the vehicle reference design with two computers. Fail-operational means staying controlled after a fault; a minimal-risk manoeuvre is the controlled stop that follows. Most timings in all four are illustrative (Thor's two model stages are NVIDIA's published figures), and several sequences are the twins' own models; the answers say which.",
    "novice": "A control loop is a machine doing the same three things over and over: look, decide, move. It has a fixed time for each round, and running over is called missing a deadline. The AI model here looks at camera pictures and decides how the robot's joints should move. Jetson is NVIDIA's line of small computers that go inside machines: the Thor for robots, and the Orin Nano Super, a small kit that runs on 15 or 25 watts. IGX is a version for factories and hospitals, with a separate small safety part that keeps watch on the main computer by listening for a regular signal called a heartbeat. DRIVE Hyperion is NVIDIA's design for a self-driving car, with two computers. The times in all four models are examples, and some of the sequences are the models' own guesses; the answers say which."
   },
   "objectives": [
    {
     "standard": "Say what an offloaded control loop adds that an on-board one does not, and why a faster remote GPU does not buy it back.",
     "novice": "Say what sending the thinking to a faraway computer adds to each round, and why a faster computer there does not make up for it."
    },
    {
     "standard": "Separate what a power mode changes from what it cannot: clocks and watts against parts and memory.",
     "novice": "Tell apart what a power setting changes (speed and heat) from what it cannot change (the parts and the memory)."
    },
    {
     "standard": "Say what a safety path must not depend on, and what detecting a hang by silence costs.",
     "novice": "Say what a safety system must never rely on, and what it costs to notice a freeze only by the silence."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaJetsonAGXThor",
     "port": 5268,
     "pageTitle": "NVIDIA Jetson AGX Thor Inside",
     "trace": "loop",
     "name": {
      "standard": "Jetson AGX Thor: one 50 ms control cycle",
      "novice": "Jetson AGX Thor: one round of a robot's loop"
     },
     "links": [
      {
       "kind": "tour",
       "id": "loop-closes-on-the-robot",
       "label": "Guided tour, where the loop closes on the robot",
       "lockedLabel": "Guided tour, at the end of the cycle",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "tour",
       "id": "the-same-loop-offloaded",
       "label": "Guided tour, at the same loop offloaded"
      },
      {
       "kind": "phase",
       "value": "act",
       "label": "Loop ledger, at the action head",
       "how": {
        "standard": "The ledger carries a second column: the same cycle with inference on a remote GPU. Read the cumulative time and the hop count for both, here and at the last step.",
        "novice": "The table has a second column: the same round with the AI running on a faraway computer. Compare the running total and the number of network trips, here and at the end."
       }
      }
     ]
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "port": 5269,
     "pageTitle": "NVIDIA Jetson Orin Nano Super Inside",
     "trace": "powermode",
     "name": {
      "standard": "Jetson Orin Nano Super: 15 W to 25 W by one command",
      "novice": "Jetson Orin Nano Super: the same kit on two power settings"
     },
     "note": {
      "standard": "Thor's ledger was time. On a small module the binding budget is watts, and this twin shows a budget being raised without a single part changing. Carry one question over: if more watts make the model faster, what did they not change?",
      "novice": "The robot's budget was time. On a small kit the budget is electricity. This model raises that budget with one command and no new parts. Ask yourself: the model runs faster, so what stayed exactly the same?"
     },
     "links": [
      {
       "kind": "tour",
       "id": "same-silicon-new-budget",
       "label": "Guided tour, at the same silicon on a new budget",
       "lockedLabel": "Guided tour, at the mode switch",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "high",
       "label": "Power-mode trace, in the 25 W row"
      }
     ]
    },
    {
     "twin": "NvidiaIGX",
     "port": 5271,
     "pageTitle": "NVIDIA IGX Inside",
     "trace": "frame",
     "name": {
      "standard": "IGX: one frame, then a hung AI stack",
      "novice": "IGX: one picture goes through, then the AI freezes"
     },
     "note": {
      "standard": "Both Jetson twins assumed the model answers. This one follows a frame from camera to display and then hangs the AI stack while the machine is moving. The thing to watch is which parts of the board the stop needs.",
      "novice": "The two models above assumed the AI always answers. Here it freezes while the machine is moving. Watch which parts of the computer are needed to stop the machine."
     },
     "links": [
      {
       "kind": "tour",
       "id": "safety-off-the-ai-path",
       "label": "Guided tour, where safety is off the AI path",
       "lockedLabel": "Guided tour, at the stop",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "detect",
       "label": "Frame trace, as the heartbeat window runs out"
      }
     ]
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "port": 5270,
     "pageTitle": "NVIDIA DRIVE Hyperion Inside",
     "trace": "drive",
     "name": {
      "standard": "DRIVE Hyperion: two computers, one drive, one fault",
      "novice": "DRIVE Hyperion: a car with two computers, and one of them fails"
     },
     "note": {
      "standard": "IGX stopped a machine by cutting it off. A car at 90 km/h cannot simply be cut off: something has to keep steering until it is stopped. This twin gives the car a second computer that was already computing the drive, and then faults the first.",
      "novice": "The factory machine could simply be switched off. A car at 90 km/h cannot: something has to keep steering until it has stopped safely. This car has a second computer that was already following along, and then the first one fails."
     },
     "links": [
      {
       "kind": "tour",
       "id": "fault-without-a-gap",
       "label": "Guided tour, at the fault without a gap",
       "lockedLabel": "Guided tour, at the fault",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "mrm",
       "label": "Drive trace, at the minimal-risk manoeuvre"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "A robot's 50 ms control cycle is run two ways: with the model on the robot's own module, or on a remote GPU that runs the model faster (24.7 ms against 39.9 ms on the module). In the twin's ledger the offloaded cycle still finishes later. What does it spend the difference on?",
     "novice": "A robot has 50 ms for each round of its loop. The AI can run on the robot's own computer, or on a faraway one that is faster. In the model's table the faraway version still finishes later. What does it spend the extra time on?"
    },
    "options": [
     {
      "standard": "Reloading the model's weights every cycle",
      "novice": "Loading the AI model again every round"
     },
     {
      "standard": "Two network crossings, one each way, that no GPU speed buys back",
      "novice": "Two trips across the network, there and back, that no fast computer can win back"
     },
     {
      "standard": "A second safety check on the returned commands",
      "novice": "Checking the answer a second time for safety"
     }
    ],
    "answer": 1,
    "reveal": {
     "standard": "The two hops. Network hops in the loop reads 0 on the robot and 2 offloaded, and only the inference stages differ between the columns. The remote GPU does its part in 24.7 ms against 39.9 ms on the module, but the uplink and downlink around it take the ledger to 65.7 ms against a 50 ms period, one deadline missed; on the robot the cycle closes at 46.9 ms with 3.1 ms of slack. Be careful what that settles. The mechanism is the lesson: a round trip is a fixed cost inside every cycle. Both inference figures are NVIDIA's: 39.9 ms for GR00T N1.7 on Thor with TensorRT and mixed NVFP4 quantization in MAXN (Jetson AI Lab), and 24.7 ms on an RTX PRO 6000 Blackwell Server Edition. The loop closes only on that build: NVIDIA's FP8 build (about 44 ms), plain TensorRT (76.8 to 81 ms) and the older N1.6 (92 ms) would all miss this period on board. The network times and every other stage are the twin's.",
     "novice": "The two network trips. The robot's own loop makes 0 trips; the faraway version makes 2, there and back, and that is the only difference between the two columns. The faraway computer is quicker at the thinking (24.7 ms against 39.9 ms), but with the travel added its round takes 65.7 ms when only 50 are allowed, so it is late once. On the robot the round takes 46.9 ms with 3.1 ms to spare. What this proves is the idea: travel time is paid in every single round, however fast the far computer is. Both thinking times are NVIDIA's own measurements, for its newest model on its fastest software setting. On NVIDIA's slower settings, or with the older model (92 ms), the thinking alone would not fit in the round, even on the robot. The travel times are the model's own examples."
    },
    "cite": [
     "NvidiaJetsonAGXThor/backend/tests/test_engine.py::test_the_offloaded_loop_takes_two_hops_and_misses",
     "NvidiaJetsonAGXThor/backend/tests/test_engine.py::test_only_inference_differs_in_the_counterfactual",
     "NvidiaJetsonAGXThor/backend/tests/test_engine.py::test_the_remote_gpu_is_faster_and_still_loses"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Which stage of the on-board cycle is the longest, and when would offloading fit after all?",
      "novice": "Which part of the robot's round takes longest? And could the faraway computer ever be fast enough?"
     },
     "a": {
      "standard": "The action stage, 26.3 ms of the 50, with the backbone before it at 13.6 ms; the two together are NVIDIA's 39.9 ms end to end. NVIDIA attributes 17.2 ms of the action stage to the action head and leaves the other 9.1 ms of the call unattributed; the twin charges it to the action stage. Offloading fits exactly when the round trip is short enough to leave the remote inference inside the period (here 14.3 ms or less), and the twin's test finds that boundary rather than asserting that remote always loses. The backbone and action-head figures are NVIDIA's; the period, the slack and the network model are illustrative.",
      "novice": "Working out the movements (the action head): 26.3 ms of the 50. The part before it, understanding the scene, takes 13.6 ms; together they are NVIDIA's 39.9 ms of thinking. NVIDIA names 17.2 ms of the movement part and does not say where the other 9.1 ms goes, so the model counts it there. The faraway computer would be fine if the network trips were short enough, and the model's test finds exactly how short that is: it does not claim faraway always loses. The network times are examples."
     },
     "cite": [
      "NvidiaJetsonAGXThor/backend/tests/test_engine.py::test_on_board_inference_is_the_longest_stage",
      "NvidiaJetsonAGXThor/backend/tests/test_engine.py::test_offloading_fits_exactly_when_the_round_trip_is_short_enough"
     ]
    },
    {
     "q": {
      "standard": "One command moves the Orin Nano kit from the 15 W row to the 25 W row. How many parts change, and what does the extra speed cost?",
      "novice": "One command switches the small kit from 15 watts to 25. How many parts were changed, and what does the extra speed cost?"
     },
     "a": {
      "standard": "None: hardware changed reads 0 and four settings change. The same model goes from 27.7 to 39.2 tokens a second, and tokens per joule fall from 1.91 to 1.63, so the faster mode is the less efficient one. The 8 GB of shared memory is the same in both rows, and it, not the watts, decides which models fit. The 27.7 is NVIDIA's published figure before the update; 39.2 is the twin's interpolation, since NVIDIA publishes no 25 W result, and the watts are illustrative.",
      "novice": "No parts at all — that counter reads 0 — only four settings. The same AI model goes from 27.7 to 39.2 words-worth (tokens) a second. But it gets less out of each unit of energy: 1.91 tokens per joule falls to 1.63. The 8 GB of memory is the same on both settings, and memory, not power, decides which models fit. NVIDIA published the 27.7; the 39.2 is the model's own estimate, and the watt figures are examples."
     },
     "cite": [
      "NvidiaJetsonOrinNanoSuper/backend/tests/test_engine.py::test_no_part_is_added_or_removed_on_any_step",
      "NvidiaJetsonOrinNanoSuper/backend/tests/test_engine.py::test_the_higher_mode_buys_fewer_tokens_per_joule",
      "NvidiaJetsonOrinNanoSuper/backend/tests/test_engine.py::test_what_fits_does_not_depend_on_the_mode"
     ]
    },
    {
     "q": {
      "standard": "The AI stack hangs while the machine is moving. How does the safety chain learn of it, how long does that take in the twin, and what does the stop need from the AI stack?",
      "novice": "The AI freezes while the machine is moving. How does the safety part find out, how long does that take in the model, and what does it need from the frozen AI to stop the machine?"
     },
     "a": {
      "standard": "By silence: it cannot inspect the hung application, only notice that heartbeats have stopped, and it cannot tell hung from slow until a window of three has been missed. That is 30 ms, the longest stage, with the machine moving throughout; the stop is asserted at 32 ms and the drive removes torque at 42 ms with the AI stack still hung. That is not yet standstill: the mass still has to brake, and in the twin's estimate it is at rest at 242 ms. Safety actions depending on the AI stack reads 0, computed by walking the map's dependency graph. The architecture, a safety island and a separate safety microcontroller, is NVIDIA's. The sequence and every figure are the twin's own model: the only timings NVIDIA publishes are for the IGX Orin reference firmware, which polls every 3 seconds and stops after 3 minutes without recovery.",
      "novice": "By the silence. It cannot look inside the frozen program; it can only notice that the regular heartbeat signal has stopped, and it waits for three missed beats to be sure. That takes 30 ms — the longest stage — and the machine keeps moving the whole time. The stop signal goes out at 32 ms and the motor loses its push at 42 ms, with the AI still frozen. The arm is still moving then: a brake brings it to rest at 242 ms, in the model's estimate. The stop needed nothing from the AI: that counter reads 0. Having a separate safety part is NVIDIA's design. The exact sequence and times are the model's own; the only timings NVIDIA has published are for an older product and are in seconds and minutes, not milliseconds."
     },
     "cite": [
      "NvidiaIGX/backend/tests/test_engine.py::test_no_safety_action_depends_on_the_ai_stack_on_any_step",
      "NvidiaIGX/backend/tests/test_engine.py::test_the_heartbeat_window_is_the_longest_stage",
      "NvidiaIGX/backend/tests/test_engine.py::test_the_counterfactual_run_never_stops_the_machine"
     ]
    },
    {
     "q": {
      "standard": "The computer in charge faults at 90 km/h. How long is the car without a healthy channel already computing the drive, and what does the survivor do?",
      "novice": "The computer driving the car fails at 90 km/h. For how long does the car have no working computer following the road? And what does the other computer do?"
     },
     "a": {
      "standard": "Never: seconds without a safe controller reads 0, because the second computer was computing the whole drive unused. The actuators hold the last valid command for 120 ms, exactly 3.0 metres at that speed, and then accept the standby's. The survivor does not finish the trip: with one safe controller left it performs a minimal-risk manoeuvre and stops the car. NVIDIA says its redundant design supports fail-operational driving. The handover, the hold, the stop and every figure are the twin's own model; NVIDIA publishes no detection or handover time, and does not say whether its software would stop or continue degraded.",
      "novice": "Never: that counter reads 0, because the second computer had been working out the drive all along without being used. For 120 ms the steering and brakes keep doing the last thing they were told — 3.0 metres of road at that speed — and then they take orders from the second computer. It does not finish the journey. With no spare left, it slows down, pulls over and stops. NVIDIA says its two-computer design is meant to keep the car under control after a failure. How the handover happens and how long it takes are the model's own; NVIDIA has not published them."
     },
     "cite": [
      "NvidiaDRIVEHyperion/backend/tests/test_engine.py::test_never_a_second_without_a_safe_controller",
      "NvidiaDRIVEHyperion/backend/tests/test_engine.py::test_the_handover_gap_is_real_bounded_and_exactly_three_metres",
      "NvidiaDRIVEHyperion/backend/tests/test_engine.py::test_the_survivor_stops_the_vehicle_and_does_not_continue_the_trip"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 3,
     "field": "duration_us",
     "value": 13600
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 4,
     "field": "duration_us",
     "value": 26300
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 4,
     "field": "phase",
     "value": "act"
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 6,
     "field": "cumulative_us",
     "value": 46900
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 6,
     "field": "slack_us",
     "value": 3100
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 7,
     "field": "cumulative_us",
     "value": 50000
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 7,
     "field": "cf_cumulative_us",
     "value": 65700
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 7,
     "field": "cf_deadlines_missed",
     "value": 1
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 7,
     "field": "deadlines_missed",
     "value": 0
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 7,
     "field": "cf_network_hops",
     "value": 2
    },
    {
     "twin": "NvidiaJetsonAGXThor",
     "step": 7,
     "field": "network_hops_in_loop",
     "value": 0
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 3,
     "field": "tokens_per_second",
     "value": 27.7
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 3,
     "field": "tokens_per_joule",
     "value": 1.91
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 4,
     "field": "settings_changed",
     "value": 4
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 5,
     "field": "tokens_per_second",
     "value": 39.2
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 5,
     "field": "tokens_per_joule",
     "value": 1.63
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 5,
     "field": "hardware_changed",
     "value": 0
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 5,
     "field": "memory_total_gb",
     "value": 8.0
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 5,
     "field": "mode_budget_watts",
     "value": 25.0
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "step": 3,
     "field": "mode_budget_watts",
     "value": 15.0
    },
    {
     "twin": "NvidiaIGX",
     "step": 8,
     "field": "heartbeats_missed",
     "value": 3
    },
    {
     "twin": "NvidiaIGX",
     "step": 8,
     "field": "stop_latency_ms",
     "value": 30
    },
    {
     "twin": "NvidiaIGX",
     "step": 8,
     "field": "machine_moving",
     "value": true
    },
    {
     "twin": "NvidiaIGX",
     "step": 9,
     "field": "stop_latency_ms",
     "value": 32
    },
    {
     "twin": "NvidiaIGX",
     "step": 10,
     "field": "stop_latency_ms",
     "value": 42
    },
    {
     "twin": "NvidiaIGX",
     "step": 10,
     "field": "ai_path_alive",
     "value": false
    },
    {
     "twin": "NvidiaIGX",
     "step": 10,
     "field": "machine_moving",
     "value": true
    },
    {
     "twin": "NvidiaIGX",
     "step": 10,
     "field": "standstill_ms",
     "value": 242
    },
    {
     "twin": "NvidiaIGX",
     "step": 10,
     "field": "safety_actions_depending_on_ai_stack",
     "value": 0
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "step": 4,
     "field": "speed_kph",
     "value": 90
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "step": 5,
     "field": "seconds_without_a_safe_controller",
     "value": 0.0
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "step": 5,
     "field": "handover_gap_ms",
     "value": 120
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "step": 5,
     "field": "handover_gap_metres",
     "value": 3.0
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "step": 5,
     "field": "safe_controllers",
     "value": 1
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "step": 6,
     "field": "authority",
     "value": "b"
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "step": 7,
     "field": "speed_kph",
     "value": 0
    }
   ],
   "bridge": {
    "text": {
     "standard": "On a robot the model's inputs arrive on wires a few centimetres long. In a datacenter they arrive over a network, and the card that receives them has quietly become a computer in its own right. The next module opens it.",
     "novice": "On a robot, the pictures reach the AI over short wires. In a data center they arrive over a network, through a card that has turned into a small computer of its own. The next module looks inside that card."
    },
    "next": "N7"
   },
   "failures": [
    {
     "twin": "NvidiaJetsonAGXThor",
     "port": 5268,
     "trace": "loop",
     "name": "Jetson AGX Thor: the loop with NVIDIA's own model times",
     "scenario": "loop-overruns",
     "at": {
      "kind": "phase",
      "value": "act"
     },
     "label": "Loop-overrun trace, paused in the action head",
     "q": {
      "standard": "The loop closed inside one period with NVIDIA's figure for GR00T N1.7 on its fastest build. Run the same ledger with NVIDIA's published stage times for the older GR00T N1.6 with plain TensorRT on this module: 38,000 µs for the backbone and 49,000 µs for the action head, against the same period. What happens to the cycle?",
      "novice": "The robot's sense, think and act cycle fitted inside its time limit with NVIDIA's timing for its newest AI model on its fastest setting. NVIDIA's published times for the older model on this computer are much longer. Run the same cycle with those numbers. What happens?"
     },
     "options": [
      "It still fits, with less slack",
      "It misses the deadline, the miss is counted, and the robot decides on every second tick",
      "It misses, so the work is sent to a remote GPU, which finishes in time"
     ],
     "answer": 1,
     "a": {
      "standard": "It overruns. The running total is 91,000 µs when the action head finishes, 41,000 µs past the deadline, and the commands leave 44,000 µs late. deadlinesMissed reads 1 from the stage that crosses the deadline, so nothing is hidden. The work comes to 94,000 µs, the loop waits 6,000 µs for the next tick, and the cycle occupies 100,000 µs, exactly 2 periods: the robot decides on every second tick. The loop still never leaves the robot (0 network hops). Offloading does not rescue it: with NVIDIA's figure for a faster remote GPU the cycle finishes at 72,000 µs, also 1 deadline late, after 2 hops. The stage times are NVIDIA's; the period, the other stages and the rule that an overrunning cycle skips the tick it missed are the twin's reading. The main trace uses NVIDIA's newer N1.7 figure; this is the older model on the same module, played in full.",
      "novice": "It runs out of time. The deadline passes while the AI model is still working, and the robot's commands go out late. The model counts that as 1 missed deadline and does not hide it. In all, one trip round the cycle now takes almost two time slots where one was allowed, so the robot makes a decision on every second tick: half as often as planned. The work still all happens on the robot. Sending it to a faster computer elsewhere does not help either: that also finishes late, and adds 2 trips across the network. The model times are NVIDIA's own; the length of the time slot is this model's choice. The main sequence uses NVIDIA's newer model; this is the older one on the same computer."
     },
     "cite": [
      "NvidiaJetsonAGXThor/backend/tests/test_scenarios.py::test_the_time_ledger_sums_exactly",
      "NvidiaJetsonAGXThor/backend/tests/test_scenarios.py::test_the_deadline_miss_is_counted_not_hidden",
      "NvidiaJetsonAGXThor/backend/tests/test_scenarios.py::test_the_stage_times_are_nvidias_own",
      "NvidiaJetsonAGXThor/backend/tests/test_scenarios.py::test_the_loop_still_closes_on_the_robot",
      "NvidiaJetsonAGXThor/backend/tests/test_scenarios.py::test_offloading_with_nvidias_figures_also_misses_and_takes_two_hops"
     ],
     "pins": [
      {
       "step": 3,
       "field": "durationUs",
       "value": 38000
      },
      {
       "step": 4,
       "field": "durationUs",
       "value": 49000
      },
      {
       "step": 4,
       "field": "cumulativeUs",
       "value": 91000
      },
      {
       "step": 4,
       "field": "overrunUs",
       "value": 41000
      },
      {
       "step": 4,
       "field": "deadlinesMissed",
       "value": 1
      },
      {
       "step": 6,
       "field": "overrunUs",
       "value": 44000
      },
      {
       "step": 6,
       "field": "cumulativeUs",
       "value": 94000
      },
      {
       "step": 7,
       "field": "durationUs",
       "value": 6000
      },
      {
       "step": 7,
       "field": "cumulativeUs",
       "value": 100000
      },
      {
       "step": 7,
       "field": "periodsUsed",
       "value": 2
      },
      {
       "agg": "max",
       "field": "networkHopsInLoop",
       "value": 0
      },
      {
       "step": 6,
       "field": "cfCumulativeUs",
       "value": 72000
      },
      {
       "step": 7,
       "field": "cfDeadlinesMissed",
       "value": 1
      },
      {
       "step": 7,
       "field": "cfNetworkHops",
       "value": 2
      }
     ]
    },
    {
     "twin": "NvidiaJetsonOrinNanoSuper",
     "port": 5269,
     "trace": "powermode",
     "name": "Jetson Orin Nano Super: the model that does not fit",
     "scenario": "model-does-not-fit",
     "at": {
      "kind": "phase",
      "value": "retry"
     },
     "label": "Does-not-fit trace, paused at the second attempt in the 25 W mode",
     "q": {
      "standard": "The Super update moved the module from a 15 W to a 25 W power mode and the same model ran faster. Now load a model that asks for 9.2 GB of the kit's 8 GB of shared memory. It is refused at 15 W. You switch to 25 W and try again. What happens?",
      "novice": "A software update let this small computer use 25 watts where it used 15, and the same AI model ran faster. Now try a bigger model, one that needs 9.2 GB of memory. The computer has 8 GB. It is refused at 15 watts. You switch to 25 watts and try again. What happens?"
     },
     "options": [
      "It loads: the higher mode raises the memory clock and makes room",
      "It is refused again, short by the same amount",
      "It loads, but runs throttled"
     ],
     "answer": 1,
     "a": {
      "standard": "Refused again, by the same 1.2 GB. The switch changes 4 settings and 0 hardware: clocks and a power budget, not the size of the pool, which is 8 GB on every step. A power mode decides how fast a model runs; memory decides whether it runs at all. Both refusals are counted, and loadsRefused ends at 2. A model that asks for 4.2 GB then loads and runs at 39.2 tokens a second in the 25 W mode. The 8 GB and both modes' limits are NVIDIA's; the clean refusal before any weight is read is the twin's reading, and was not observed on a kit.",
      "novice": "It is refused again, and it is too big by exactly the same amount, 1.2 GB. Changing the power setting changes 4 speed settings and no parts. It makes the computer faster, not bigger: the memory is 8 GB whatever the setting. So power decides how fast a model runs, and memory decides whether it can run at all. Both refusals are counted. A smaller model, needing 4.2 GB, then loads and runs. The 8 GB is NVIDIA's own figure; the tidy way the model is turned away here is this model's reading, not something seen on a real kit."
     },
     "cite": [
      "NvidiaJetsonOrinNanoSuper/backend/tests/test_scenarios.py::test_the_power_mode_changes_nothing_about_fit",
      "NvidiaJetsonOrinNanoSuper/backend/tests/test_scenarios.py::test_the_shortfall_is_the_engines_own_memory_ledger",
      "NvidiaJetsonOrinNanoSuper/backend/tests/test_scenarios.py::test_every_refusal_is_counted_and_the_count_never_falls",
      "NvidiaJetsonOrinNanoSuper/backend/tests/test_scenarios.py::test_the_pool_is_eight_gigabytes_on_every_step_and_never_overfilled"
     ],
     "pins": [
      {
       "step": 2,
       "field": "modeBudgetWatts",
       "value": 15.0
      },
      {
       "step": 4,
       "field": "modeBudgetWatts",
       "value": 25.0
      },
      {
       "step": 2,
       "field": "memoryRequestedGb",
       "value": 9.2
      },
      {
       "step": 2,
       "field": "memoryShortGb",
       "value": 1.2
      },
      {
       "step": 4,
       "field": "memoryRequestedGb",
       "value": 9.2
      },
      {
       "step": 4,
       "field": "memoryShortGb",
       "value": 1.2
      },
      {
       "step": 2,
       "field": "settingsChanged",
       "value": 0
      },
      {
       "step": 4,
       "field": "settingsChanged",
       "value": 4
      },
      {
       "agg": "max",
       "field": "hardwareChanged",
       "value": 0
      },
      {
       "step": 0,
       "field": "memoryTotalGb",
       "value": 8.0
      },
      {
       "agg": "max",
       "field": "memoryTotalGb",
       "value": 8.0
      },
      {
       "step": 6,
       "field": "loadsRefused",
       "value": 2
      },
      {
       "step": 5,
       "field": "memoryRequestedGb",
       "value": 4.2
      },
      {
       "step": 5,
       "field": "tokensPerSecond",
       "value": 39.2
      }
     ]
    },
    {
     "twin": "NvidiaIGX",
     "port": 5271,
     "trace": "frame",
     "name": "IGX: the safety microcontroller itself goes silent",
     "scenario": "safety-mcu-heartbeat-lost",
     "at": {
      "kind": "phase",
      "value": "safe"
     },
     "label": "Silent-MCU trace, paused with the machine stopped",
     "q": {
      "standard": "Before, the AI stack hung and the safety parts stopped the machine anyway. Now the AI stack is healthy, and the safety microcontroller, the part that commands the stop, is the one that goes silent. Nothing left on the board can command a stop. What does the machine do?",
      "novice": "Before, the AI software froze and a small safety chip stopped the machine. This time the AI software is fine, and the small safety chip is the part that dies. There is now nothing on the board that can send a stop signal. What does the machine do?"
     },
     "options": [
      "It keeps running: the AI stack is healthy and nothing asked for a stop",
      "It keeps running until the AI stack notices and stops it",
      "It stops, because the run permit lapses when nobody refreshes it"
     ],
     "answer": 2,
     "a": {
      "standard": "It stops: torque comes off 40 ms after the microcontroller goes silent. The machine runs only while a run permit keeps being refreshed, so silence does not have to be a command: the design makes silence mean stop. After 3 missed refreshes the permit lapses and the drive removes torque; the axis is at rest 200 ms later, at 240 ms, an estimate. The AI path is alive on every step and plays no part in this: the frame in flight still reaches the display (46 ms glass to glass, 2 frames shown), and safetyActionsDependingOnAiStack stays 0. The cost is availability, since a machine that was doing nothing wrong is down until the microcontroller is reset. NVIDIA documents the parts and publishes no stop circuit and nothing about the safety microcontroller failing; the run permit and its timing illustrate ordinary de-energise-to-trip practice, which is the integrator's design.",
      "novice": "It stops. The motor's power is cut 40 thousandths of a second later, and a brake brings the arm to rest at 240, an estimate. The machine is only allowed to move while the safety chip keeps saying \"safe to run\", over and over. When the chip goes quiet, that message stops coming, and after 3 missed messages the motor's power is cut. Nobody has to send a stop signal: silence counts as stop. The AI software carries on showing pictures the whole time and has nothing to do with it. The price is that a machine doing nothing wrong has been stopped, and it stays stopped until the chip is restarted. NVIDIA describes the parts but not this circuit; the arrangement shown is common safety practice, drawn here as an example."
     },
     "cite": [
      "NvidiaIGX/backend/tests/test_scenarios.py::test_the_machine_stops",
      "NvidiaIGX/backend/tests/test_scenarios.py::test_the_ai_stacks_health_is_irrelevant_to_the_stop",
      "NvidiaIGX/backend/tests/test_scenarios.py::test_the_stop_is_computed_from_the_graph_not_typed_in",
      "NvidiaIGX/backend/tests/test_scenarios.py::test_the_stop_ledger_closes",
      "NvidiaIGX/backend/tests/test_scenarios.py::test_the_frame_path_is_untouched"
     ],
     "pins": [
      {
       "step": 1,
       "field": "smcuAlive",
       "value": false
      },
      {
       "step": 2,
       "field": "permitRefreshesMissed",
       "value": 3
      },
      {
       "step": 2,
       "field": "runPermitHeld",
       "value": false
      },
      {
       "step": 3,
       "field": "stopLatencyMs",
       "value": 40
      },
      {
       "step": 3,
       "field": "machineMoving",
       "value": true
      },
      {
       "step": 3,
       "field": "standstillMs",
       "value": 240
      },
      {
       "step": 3,
       "field": "aiPathAlive",
       "value": true
      },
      {
       "step": 4,
       "field": "aiPathAlive",
       "value": true
      },
      {
       "agg": "max",
       "field": "safetyActionsDependingOnAiStack",
       "value": 0
      },
      {
       "step": 4,
       "field": "glassToGlassMs",
       "value": 46
      },
      {
       "step": 4,
       "field": "framesDisplayed",
       "value": 2
      }
     ]
    },
    {
     "twin": "NvidiaDRIVEHyperion",
     "port": 5270,
     "trace": "drive",
     "name": "DRIVE Hyperion: both computers fault",
     "scenario": "both-computers-fault",
     "at": {
      "kind": "phase",
      "value": "fallback"
     },
     "label": "Double-fault trace, paused during the last-resort stop",
     "q": {
      "standard": "One computer faulted and the other, already computing, took over after a short hold. Now the second computer faults 60 ms into that hold, before its commands are accepted. The car is at 90 km/h with no computer fit to drive it. Is there any step where nothing is in charge of the actuators?",
      "novice": "Before, one of the car's two computers broke and the other took over. This time the second computer breaks too, a moment after the first and before it has taken over. The car is doing 90 km/h and neither computer can drive it. Is there any moment when nothing at all is in charge of the brakes and steering?"
     },
     "options": [
      "Yes: between the second fault and the stop, nobody is in charge",
      "No: the actuators hold the last command for the budget, then the vehicle's own brake controller stops the car",
      "No: the first computer restarts in time to take over"
     ],
     "answer": 1,
     "a": {
      "standard": "No step has nobody in charge. safeControllers falls to 0, and the actuators keep holding the last command for exactly the 200 ms budget, 5.0 m of travel. Then authority passes to the vehicle's own brake controller, which stops the car in its lane in 6,250 ms and 78.125 m. The headline counter is honest about what that means: seconds without a safe controller, 0.0 before the faults, reads 6.39. The authority ledger gains a vehicle row, 16,250 ms by the end, and still sums to the clock, and singlePointsOfFailure stays 0, because it took two faults to get here. The car stops where it is and does not finish the trip, as before, but by a cruder path. All of this is illustrative: NVIDIA publishes the goal of a minimal-risk condition and nothing about a fault in both computers.",
      "novice": "No. Something is always in charge. First the brakes and steering simply keep doing the last thing they were told, for 200 thousandths of a second, in which the car travels 5 metres. Then the car's own braking system, which is separate from both computers, takes over and stops the car in its lane in about 78 metres. The model does not pretend this is comfortable: it counts 6.39 seconds during which no working computer was driving. But at no point were the controls left to nobody. All of this is an illustration. NVIDIA says its aim is to bring the car to a safe state and does not publish what happens when both computers fail."
     },
     "cite": [
      "NvidiaDRIVEHyperion/backend/tests/test_scenarios.py::test_no_step_has_nobody_in_charge",
      "NvidiaDRIVEHyperion/backend/tests/test_scenarios.py::test_the_car_reaches_a_stop_by_the_last_resort_path",
      "NvidiaDRIVEHyperion/backend/tests/test_scenarios.py::test_the_authority_ledger_sums_to_the_clock_with_the_last_resort_as_a_row",
      "NvidiaDRIVEHyperion/backend/tests/test_scenarios.py::test_the_hold_runs_to_the_budget_and_never_past_it",
      "NvidiaDRIVEHyperion/backend/tests/test_scenarios.py::test_a_double_fault_is_not_a_single_point_of_failure"
     ],
     "pins": [
      {
       "step": 0,
       "field": "speedKph",
       "value": 90
      },
      {
       "step": 1,
       "field": "durationMs",
       "value": 60
      },
      {
       "step": 2,
       "field": "safeControllers",
       "value": 0
      },
      {
       "step": 2,
       "field": "authority",
       "value": "held"
      },
      {
       "step": 2,
       "field": "handoverGapMs",
       "value": 200
      },
      {
       "step": 2,
       "field": "handoverGapMetres",
       "value": 5.0
      },
      {
       "step": 3,
       "field": "authority",
       "value": "vehicle"
      },
      {
       "step": 3,
       "field": "durationMs",
       "value": 6250
      },
      {
       "step": 3,
       "field": "fallbackStopMetres",
       "value": 78.125
      },
      {
       "step": 0,
       "field": "secondsWithoutASafeController",
       "value": 0.0
      },
      {
       "step": 4,
       "field": "secondsWithoutASafeController",
       "value": 6.39
      },
      {
       "step": 4,
       "field": "authorityMsVehicle",
       "value": 16250
      },
      {
       "agg": "max",
       "field": "singlePointsOfFailure",
       "value": 0
      }
     ]
    }
   ]
  },
  {
   "id": "N7",
   "title": "The adapter is a computer",
   "core": false,
   "idea": {
    "standard": "The network card in an AI server does work the operating system used to do, and one kind of card runs an operating system of its own. Two twins ask what the host is still needed for, and what the host can no longer touch.",
    "novice": "The network card in an AI server now does jobs the main computer used to do, and one kind of card is a whole second computer. Two models ask what the main computer is still needed for, and what it is no longer allowed to touch."
   },
   "prereqs": [
    "M8"
   ],
   "background": {
    "standard": "The kernel is the operating system's privileged core; an ordinary socket send copies data into it and crosses into it with a system call. RDMA (remote direct memory access) lets an adapter read and write registered memory on another machine directly; registering pins the memory so its addresses cannot change, and a queue pair is RDMA's connection object. GPUDirect RDMA does this to GPU memory. A ConnectX-8 SuperNIC is NVIDIA's 800 Gb/s adapter. A DPU (data processing unit) such as BlueField-3 is an adapter with its own Arm cores and operating system; the operator's network policy runs there. Its modes matter: in the default DPU mode the host is trusted, and Zero Trust mode takes the host's privileges over the card away. Tenant here means a customer who has root on the whole host. Timings and counts in both twins are illustrative.",
    "novice": "The kernel is the core of the operating system, the part every program normally has to go through to send data. RDMA is a way for a network card to copy data straight from one machine's memory to another's without going through it; first the memory has to be registered, which means pinned in place so the card can find it. ConnectX-8 is NVIDIA's very fast network card. A DPU, such as the BlueField-3, is a network card with its own small processor and its own operating system, so the company that owns the data center can run its rules there instead of on the server. A tenant is a customer who rents the whole server and has full control (root) of it. Zero Trust mode is the card setting that stops the server from changing the card. The times and counts in both models are examples."
   },
   "objectives": [
    {
     "standard": "Separate RDMA's control path, where the kernel works, from its data path, where it does not, and say what the setup costs.",
     "novice": "Tell apart the setting-up, which the operating system does, from the moving of data, which it does not, and say what the setting-up costs."
    },
    {
     "standard": "Say what a DPU moves off the host, and the condition under which a hostile host cannot change it.",
     "novice": "Say what a DPU takes away from the server, and when a hostile server truly cannot change it."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaConnectX8",
     "port": 5273,
     "pageTitle": "NVIDIA ConnectX-8 SuperNIC Inside",
     "trace": "transfer",
     "name": {
      "standard": "ConnectX-8: one tensor between two GPU servers",
      "novice": "ConnectX-8: moving 64 GB between two servers"
     },
     "links": [
      {
       "kind": "tour",
       "id": "kernel-leaves-the-data-path",
       "label": "Guided tour, where the kernel leaves the data path",
       "lockedLabel": "Guided tour, as the data starts to move",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "register",
       "label": "Transfer trace, at the registration"
      },
      {
       "kind": "phase",
       "value": "transfer",
       "label": "Transfer trace, GPU memory to GPU memory",
       "lockedLabel": "Transfer trace, as the data moves",
       "how": {
        "standard": "The counters come in pairs: this route, and the socket route on the same map. Read copies through host memory and kernel crossings per message for both.",
        "novice": "The counters come in pairs: this route, and the ordinary route through the operating system. Compare the number of copies and the number of trips into the operating system."
       }
      }
     ]
    },
    {
     "twin": "NvidiaBlueField3",
     "port": 5272,
     "pageTitle": "NVIDIA BlueField-3 DPU Inside",
     "trace": "tenant",
     "name": {
      "standard": "BlueField-3: a bare-metal tenant's life on a DPU",
      "novice": "BlueField-3: renting out a server whose network card is a second computer"
     },
     "note": {
      "standard": "ConnectX-8 took the kernel out of the data path. BlueField-3 goes further and takes the host out of the control path: the policy that decides which packets leave lives on the card's own cores, where the tenant's root does not reach. Whether that holds depends on a mode, and the mode is the thing to find.",
      "novice": "The first card moved data without bothering the operating system. This one goes further: the rules about which data may leave the server live on the card itself, where the customer cannot reach them even with full control of the server. Whether that is really true depends on a setting. Find that setting."
     },
     "links": [
      {
       "kind": "tour",
       "id": "host-owned-policy-holds",
       "label": "Guided tour, where the host is owned and the policy holds",
       "lockedLabel": "Guided tour, with root on the host",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "lockdown",
       "label": "Tenant trace, as Zero Trust mode is set and the card is power cycled"
      },
      {
       "kind": "step",
       "value": 9,
       "expectPhase": "compromise",
       "label": "Tenant trace, as root on the host tries the card"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "Two servers move a 64 GB tensor from one GPU's memory to the other's over RDMA. While the data is moving, how many times per message does the transfer cross into the operating-system kernel?",
     "novice": "Two servers copy 64 GB from one graphics chip's memory to another's using RDMA. While the data is moving, how many times per message does it pass through the operating system?"
    },
    "options": [
     {
      "standard": "Twice, as a socket send and receive would",
      "novice": "Twice: once to send and once to receive"
     },
     {
      "standard": "Once, so the kernel can check the address",
      "novice": "Once, so the operating system can check where it is going"
     },
     {
      "standard": "Never: the kernel finished its work before the first byte",
      "novice": "Never: the operating system did its part before the data started"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "Never. Kernel crossings per message and copies through host memory both read 0, counted from the route the payload takes on the map; the socket route beside it reads 2 and 4, and would have written 256 GB into host memory to deliver 64. The kernel is not absent, it is early: it makes 16 calls to open, register and connect, the count is flat while data moves, and it returns only at teardown. The cost is registration: a kernel call on each server and memory held pinned. NVIDIA's GPUDirect RDMA guide says pinning GPU memory is expensive, “taking up to milliseconds”, and recommends keeping memory pinned between transfers; the trace's 8 ms is the twin's choice inside that bound. That it is paid once and reused is the sourced part.",
     "novice": "Never. The counters for trips into the operating system and for extra copies both read 0. The ordinary route beside it reads 2 trips and 4 copies per message, and would have written 256 GB into the server's memory to deliver 64. The operating system is still needed, but before, not during: it makes 16 calls to set everything up, none while the data moves, and comes back only to tidy up. The cost is the setting-up, especially pinning the memory. The model shows 8 milliseconds for it, its own choice inside what NVIDIA's guide says: pinning is expensive, “up to milliseconds”, and that you should do it once and keep it."
    },
    "cite": [
     "NvidiaConnectX8/backend/tests/test_engine.py::test_host_memory_copies_and_kernel_crossings_are_zero_on_every_step",
     "NvidiaConnectX8/backend/tests/test_engine.py::test_the_zeros_are_counted_from_the_drawn_path_not_asserted",
     "NvidiaConnectX8/backend/tests/test_engine.py::test_kernel_calls_grow_only_in_control_phases_and_are_flat_in_between"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "A second tensor goes over the same connection. What setup is paid again?",
      "novice": "A second 64 GB is sent over the same connection. How much of the setting-up has to be done again?"
     },
     "a": {
      "standard": "None: kernel calls stay at 16 while delivered payload goes from 64 to 128 GB. That is why RDMA suits large or repeated transfers and is a poor trade for one small message: the setup is 16 kernel calls and 108 ms, which a single message of about a gigabyte or less never earns back.",
      "novice": "None. The count of operating-system calls stays at 16 while the data delivered goes from 64 to 128 GB. That is why this method suits big or repeated transfers and is a bad deal for one small message: the setting-up is 16 operating-system calls and 108 ms, which one message of about a gigabyte or less never earns back."
     },
     "cite": [
      "NvidiaConnectX8/backend/tests/test_engine.py::test_reuse_pays_no_setup",
      "NvidiaConnectX8/backend/tests/test_engine.py::test_registration_is_inside_nvidias_bound_and_shorter_than_the_transfer"
     ]
    },
    {
     "q": {
      "standard": "Root on the host makes six attempts on the card and its policy. How many succeed, and what does that depend on?",
      "novice": "Someone with full control of the server tries six ways to get at the card and its rules. How many work, and what does that depend on?"
     },
     "a": {
      "standard": "None: policy changes from the host reads 0 after six attempts, the forbidden traffic is all dropped, and the policy version moves only when the operator changes it over the out-of-band port. It depends on the lockdown step. The card ships in DPU mode, which NVIDIA's own table lists as host-trusted, and the twin's test runs the same attempts in that mode and they succeed. Zero Trust mode is what refuses them, and it is not live when the command returns: NVIDIA documents that it needs a reset, a power cycle for the RShim restriction, and the trace draws that power cycle as its own step, the longest of the trace at the twin's illustrative 240 seconds.",
      "novice": "None. The counter for rule changes made from the server reads 0 after six tries, the forbidden traffic is all thrown away, and the rules change only when the data center's operator changes them through a separate management connection. It depends on one earlier step: switching the card to Zero Trust mode. The card does not come that way. As shipped, the server is trusted, and the model's test shows the same six tries working. Also, the switch only takes effect after the card is restarted. The model shows that restart as a step of its own: the card is switched off and on, and it is the longest wait in the story, four minutes in this model, a made-up figure."
     },
     "cite": [
      "NvidiaBlueField3/backend/tests/test_engine.py::test_six_attempts_are_made_and_none_changes_the_policy",
      "NvidiaBlueField3/backend/tests/test_engine.py::test_the_same_attempts_succeed_in_the_mode_the_card_ships_in",
      "NvidiaBlueField3/backend/tests/test_engine.py::test_the_lockdown_step_is_what_makes_the_difference"
     ]
    },
    {
     "q": {
      "standard": "Which of the server's two computers is running first, and how many host cores does the operator's infrastructure use?",
      "novice": "The server has two computers in it. Which starts first, and how many of the main computer's processor cores do the operator's own programs use?"
     },
     "a": {
      "standard": "The DPU, with the host still off; and none. Host cores spent on infrastructure reads 0, all 64 host cores go to the tenant, and the operator's infrastructure tasks run on 5 of the card's Arm cores instead. The twin's test runs the same tasks in NIC mode and they land on host cores. That the card's controller comes up on standby power with the host off is the twin's reading; the sources it read establish the integrated management controller, not that behaviour in those words.",
      "novice": "The card's computer, while the main one is still off; and none. The counter for main-computer cores used by the operator reads 0. All 64 cores go to the customer, and the operator's own programs run on 5 of the card's own cores. Without the DPU those same jobs would take cores from the customer. That the card starts on standby power with the server off is the model's reading, not something NVIDIA states in so many words."
     },
     "cite": [
      "NvidiaBlueField3/backend/tests/test_engine.py::test_the_dpu_boots_first_and_independently",
      "NvidiaBlueField3/backend/tests/test_engine.py::test_no_host_core_is_ever_spent_on_infrastructure",
      "NvidiaBlueField3/backend/tests/test_engine.py::test_the_same_tasks_in_nic_mode_land_on_host_cores"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaConnectX8",
     "step": 5,
     "field": "kernel_crossings_per_message",
     "value": 0
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 5,
     "field": "host_memory_copies",
     "value": 0
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 5,
     "field": "cf_kernel_crossings_per_message",
     "value": 2
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 5,
     "field": "cf_host_memory_copies",
     "value": 4
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 2,
     "field": "pinned_gb",
     "value": 64
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 2,
     "field": "elapsed_ms",
     "value": 48
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 1,
     "field": "elapsed_ms",
     "value": 40
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 4,
     "field": "control_path_kernel_calls",
     "value": 16
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 6,
     "field": "control_path_kernel_calls",
     "value": 16
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 6,
     "field": "payload_delivered_gb",
     "value": 64
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 6,
     "field": "cf_host_bytes_written_gb",
     "value": 256
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 8,
     "field": "control_path_kernel_calls",
     "value": 16
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 8,
     "field": "payload_delivered_gb",
     "value": 128
    },
    {
     "twin": "NvidiaConnectX8",
     "step": 9,
     "field": "control_path_kernel_calls",
     "value": 26
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 1,
     "field": "dpu_mode",
     "value": "dpu"
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 2,
     "field": "dpu_up",
     "value": true
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 2,
     "field": "host_powered",
     "value": false
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 4,
     "field": "dpu_mode",
     "value": "zero-trust"
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 6,
     "field": "host_cores_for_tenant",
     "value": 64
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 6,
     "field": "dpu_arm_cores_busy",
     "value": 5
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 6,
     "field": "host_cores_spent_on_infrastructure",
     "value": 0
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 9,
     "field": "phase",
     "value": "compromise"
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 10,
     "field": "host_attempts_total",
     "value": 6
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 10,
     "field": "policy_changes_from_host",
     "value": 0
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 10,
     "field": "policy_version",
     "value": 1
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 10,
     "field": "packets_dropped",
     "value": 5000
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 10,
     "field": "packets_forwarded",
     "value": 1000001
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 11,
     "field": "policy_version",
     "value": 2
    },
    {
     "twin": "NvidiaBlueField3",
     "step": 11,
     "field": "policy_changes_from_operator",
     "value": 2
    }
   ],
   "bridge": {
    "text": {
     "standard": "Adapters connect servers. Fill a rack with them and the limits stop being software: watts in a budget, cables in a tray, transceivers in a faceplate, amps in a busbar. The last module in this track takes those away one at a time.",
     "novice": "Network cards join servers together. Fill a whole rack and the limits become physical: how much power, how many cables, how much copper. The last module in this track removes those limits one at a time and shows what each removal costs."
    },
    "next": "N8"
   },
   "failures": [
    {
     "twin": "NvidiaConnectX8",
     "port": 5273,
     "trace": "transfer",
     "name": "ConnectX-8: the registration is refused",
     "scenario": "registration-fails",
     "at": {
      "kind": "phase",
      "value": "register"
     },
     "label": "Registration-refused trace, paused at the refusal",
     "q": {
      "standard": "The transfer begins by registering 64 GB of GPU memory so the adapter can reach it directly. This time only 32 GB can be pinned, and the registration is refused on both servers. What moves across the link?",
      "novice": "Before any data moves, the programs ask to lock 64 GB of graphics memory in place so the network card can reach it directly. This time only 32 GB can be locked, and the request is refused. What gets sent across the cable?"
     },
     "options": [
      "All 64 GB, by a copy through host RAM and the kernel's network stack",
      "The 32 GB that could be pinned",
      "Nothing: the refusal is reported and no other path is substituted"
     ],
     "answer": 2,
     "a": {
      "standard": "Nothing. With no registered region there are no keys, the queue pair never leaves reset, and payloadDeliveredGb is 0 on every step. As important, silentFallbacks is 0 and the socket-path counters never move: nothing quietly reroutes 64 GB through host RAM, where it would arrive much later and look like a slow network. The application is told, and gives back what it opened; the control path ends at 18 kernel calls, 10 of them made by the time of the refusal. A fast path that fails loudly is a property worth checking for. The limit on how much GPU memory can be exposed to the adapter (the GPU's BAR size) and the fact that registration reports failure to its caller are documented by NVIDIA; the 32 GB figure, the timings and an application that stops and reports are the twin's reading. Middleware may choose another transport, but visibly.",
      "novice": "Nothing at all. The fast route needs the memory locked first, and without that it cannot start. Just as important, nothing quietly switches to the slow route, where the data would be copied through the computer's ordinary memory and take far longer. The program is told the request was refused, and it hands back what it had opened. That matters to whoever runs the system: a job that fails with a clear message is easier to deal with than a job that secretly runs many times slower. The limit on how much graphics memory can be locked is documented by NVIDIA; the 32 GB figure and the program's tidy response are this model's reading."
     },
     "cite": [
      "NvidiaConnectX8/backend/tests/test_scenarios.py::test_zero_bytes_move",
      "NvidiaConnectX8/backend/tests/test_scenarios.py::test_nothing_falls_back_silently_to_a_copy_path",
      "NvidiaConnectX8/backend/tests/test_scenarios.py::test_the_refusal_is_real",
      "NvidiaConnectX8/backend/tests/test_scenarios.py::test_the_control_ledger_counts_the_refused_calls_and_no_deregistration"
     ],
     "pins": [
      {
       "step": 2,
       "field": "requestedGb",
       "value": 64
      },
      {
       "step": 2,
       "field": "pinnableGb",
       "value": 32
      },
      {
       "step": 2,
       "field": "registrationRefused",
       "value": true
      },
      {
       "step": 2,
       "field": "queuePairState",
       "value": "reset"
      },
      {
       "agg": "max",
       "field": "payloadDeliveredGb",
       "value": 0
      },
      {
       "agg": "max",
       "field": "silentFallbacks",
       "value": 0
      },
      {
       "agg": "max",
       "field": "pinnedGb",
       "value": 0
      },
      {
       "agg": "max",
       "field": "cfHostBytesWrittenGb",
       "value": 0
      },
      {
       "step": 2,
       "field": "controlPathKernelCalls",
       "value": 10
      },
      {
       "step": 4,
       "field": "controlPathKernelCalls",
       "value": 18
      }
     ]
    },
    {
     "twin": "NvidiaBlueField3",
     "port": 5272,
     "trace": "tenant",
     "name": "BlueField-3: left in the mode it ships in",
     "scenario": "left-in-dpu-mode",
     "at": {
      "kind": "phase",
      "value": "compromise"
     },
     "label": "DPU-mode trace, paused as root on the host tries the card",
     "q": {
      "standard": "In Zero Trust mode, root on the host made six attempts on the card and changed nothing. This time the operator never applies the restriction, and the card stays in the mode it ships in. The same six attempts are made. How many change the operator's policy, and can the operator tell afterwards who changed it?",
      "novice": "When the cloud company locked the network card first, the customer's server tried six ways to tamper with it and none worked. This time nobody locks the card, so it stays in its factory setting. The server tries the same six things. How many of them change the rules on the card, and is there a record of who did it?"
     },
     "options": [
      "None: the policy lives on the card's own cores in either mode",
      "Three change it, and the card records no difference between host and operator",
      "Three change it, and every change is attributed to whoever made it"
     ],
     "answer": 2,
     "a": {
      "standard": "Three of the 6 attempts change the policy, and 2 more read the card's state. In its shipping mode the card trusts the host: the host administrator may update and reconfigure it, so the isolation the tenant story depends on is a setting somebody has to apply before the host is powered. What still holds is the accounting. Every attempt is counted, and the policy version is always the operator's changes plus the host's: 4 at the paused step with 3 from the host, 5 at the end with 2 from the operator. Host cores spent on infrastructure stays 0. That this mode is the default for DPU models and is host-trusted is NVIDIA's documentation; each channel succeeding, the split between changes and reads, and the quarantine that follows are the twin's reading.",
      "novice": "Three of the 6 attempts change the rules, and 2 more read the card's private settings. In its factory setting the card trusts the server it is plugged into, so the protection only exists if someone switches it on before the customer gets the server. What still works is the record: every attempt is counted, and every change to the rules is marked with who made it. By the end the rules have been changed 5 times, 2 by the cloud company and 3 by the server. That the factory setting trusts the server is in NVIDIA's documentation; the details of which attempts get through are this model's reading."
     },
     "cite": [
      "NvidiaBlueField3/backend/tests/test_scenarios.py::test_every_attempt_is_counted",
      "NvidiaBlueField3/backend/tests/test_scenarios.py::test_every_policy_change_is_attributed",
      "NvidiaBlueField3/backend/tests/test_scenarios.py::test_the_totals_are_the_mode_tables_dpu_row",
      "NvidiaBlueField3/backend/tests/test_scenarios.py::test_only_the_mode_and_the_words_differ_from_the_happy_path"
     ],
     "pins": [
      {
       "step": 9,
       "field": "dpuMode",
       "value": "dpu"
      },
      {
       "step": 13,
       "field": "hostAttemptsTotal",
       "value": 6
      },
      {
       "step": 9,
       "field": "policyChangesFromHost",
       "value": 3
      },
      {
       "step": 13,
       "field": "policyChangesFromHost",
       "value": 3
      },
      {
       "step": 13,
       "field": "hostReadsOfDpuState",
       "value": 2
      },
      {
       "step": 9,
       "field": "policyVersion",
       "value": 4
      },
      {
       "step": 13,
       "field": "policyVersion",
       "value": 5
      },
      {
       "step": 13,
       "field": "policyChangesFromOperator",
       "value": 2
      },
      {
       "agg": "max",
       "field": "hostCoresSpentOnInfrastructure",
       "value": 0
      }
     ]
    }
   ]
  },
  {
   "id": "N8",
   "title": "The rack: amps, watts, cables and light",
   "core": false,
   "idea": {
    "standard": "At rack scale the limits are physical: amps in a busbar, watts in a budget, cables in a tray, transceivers in a faceplate. Four twins each delete one of those things and then present the bill for deleting it.",
    "novice": "A full rack of AI computers runs into physical limits: how much current its power bars can carry, how many watts it is allowed, how many cables fit, how many plug-in parts its switches need. Four models each remove one of those things and then show what removing it costs."
   },
   "prereqs": [
    "M4"
   ],
   "background": {
    "standard": "A busbar is the solid conductor that distributes power down a rack; power is volts times amps, so the same watts at a higher voltage need fewer amps and less copper. Today's racks distribute 54 V DC made by power shelves in the rack; NVIDIA's 800 VDC architecture, with the Kyber rack, is announced and not yet in volume service. Grace is NVIDIA's Arm server CPU; its Superchip module carries two processors and their LPDDR5X memory together, with no DIMM slots. The Vera Rubin NVL72 compute tray replaces internal cables with a midplane that modules blind-mate to, meaning they connect by being pushed home. Co-packaged optics puts the optical engine beside the switch chip in place of pluggable transceivers at the faceplate. A counterfactual column in each twin is the same machine built the older way. Stage efficiencies, service times and several counts are illustrative; the answers say which figures are NVIDIA's.",
    "novice": "Electric power is volts multiplied by amps. A busbar is the thick metal bar that carries power down a rack, and the more amps it carries the thicker it has to be. Racks today run their bars at 54 volts. NVIDIA has announced a design that uses 800 volts instead, with a rack called Kyber; it is not yet in ordinary use. Grace is NVIDIA's processor for servers, sold as a module with its memory built on, so there are no slots to add or swap memory sticks (DIMMs). The Vera Rubin tray is a shelf of the next AI rack whose parts plug into a central board instead of being joined by cables. Co-packaged optics means building the light-making parts of a network switch inside it, next to its main chip, where today they are separate plug-in modules (transceivers) on the front. Each model has a second column showing the same thing built the old way. Many of the figures are examples; the answers say which ones are NVIDIA's."
   },
   "objectives": [
    {
     "standard": "Compute busbar current from power and voltage, and say what the 800 V path deletes from the rack.",
     "novice": "Work out how many amps a power bar carries from its watts and volts, and say what the 800-volt design takes out of the rack."
    },
    {
     "standard": "Say what co-packaged memory buys inside a rack power budget, and what a memory fault then costs.",
     "novice": "Say what building the memory onto the processor buys when power is limited, and what a memory fault then costs."
    },
    {
     "standard": "Separate what a cable-free tray and a transceiver-free switch delete from what they move to a harder repair.",
     "novice": "Tell apart what a tray without cables and a switch without plug-in parts get rid of from what they make harder to repair."
    }
   ],
   "entries": [
    {
     "twin": "NvidiaKyber800VDC",
     "port": 5276,
     "pageTitle": "NVIDIA 800 VDC and Kyber Inside",
     "trace": "powerpath",
     "name": {
      "standard": "800 VDC and Kyber: one megawatt from grid to GPU",
      "novice": "800 volts and Kyber: one megawatt on its way to the chips"
     },
     "links": [
      {
       "kind": "tour",
       "id": "same-megawatt-fewer-amps",
       "label": "Guided tour, at the same megawatt on fewer amps",
       "lockedLabel": "Guided tour, at full load",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "protect",
       "label": "Power path, at the insulation check and precharge"
      },
      {
       "kind": "phase",
       "value": "load",
       "label": "Power path, with one megawatt on the busbar",
       "how": {
        "standard": "The ledger has a 54 V column beside the 800 V one, pinned to the same megawatt at the rack busbar. Read busbar amps, copper and conversion stages for both.",
        "novice": "The table has a 54-volt column beside the 800-volt one, both carrying the same megawatt. Compare the amps, the weight of copper and the number of conversions."
       }
      }
     ]
    },
    {
     "twin": "NvidiaGraceCPU",
     "port": 5275,
     "pageTitle": "NVIDIA Grace CPU Superchip Inside",
     "trace": "watts",
     "name": {
      "standard": "Grace CPU Superchip: a rack filled inside a power budget",
      "novice": "Grace: filling a rack without going over its power limit"
     },
     "note": {
      "standard": "Kyber changed how a megawatt arrives. Most racks are not megawatt racks: they have a fixed budget, here 20 kW, and the question is how many nodes fit under it. This twin moves the memory onto the processor module and counts.",
      "novice": "Kyber was about getting a huge amount of power into a rack. Most racks have a modest fixed limit — here 20 kilowatts — and the question is how many servers fit under it. This model builds the memory onto the processor and counts."
     },
     "links": [
      {
       "kind": "tour",
       "id": "memory-on-the-module",
       "label": "Guided tour, at the memory on the module",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "fill",
       "label": "Rack trace, as the rack is filled"
      },
      {
       "kind": "phase",
       "value": "swap",
       "label": "Rack trace, at the memory fault's repair",
       "lockedLabel": "Rack trace, at the repair"
      }
     ]
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "port": 5277,
     "pageTitle": "NVIDIA Vera Rubin NVL72 Compute Tray Inside",
     "trace": "assemble",
     "name": {
      "standard": "Vera Rubin NVL72: one compute tray, assembled and serviced",
      "novice": "Vera Rubin: one shelf of the rack, built and then repaired"
     },
     "note": {
      "standard": "The watts fit. Now the tray has to be built, eighteen to a rack, and then repaired in place. This twin counts every join inside one tray and runs the same parts list through an older, cabled design beside it.",
      "novice": "The power fits. Now the shelf has to be put together — eighteen of them in a rack — and later repaired. This model counts every connection inside one shelf, and counts the same parts wired the old way beside it."
     },
     "links": [
      {
       "kind": "tour",
       "id": "tray-without-cables",
       "label": "Guided tour, at the tray without cables",
       "lockedLabel": "Guided tour, at the running tray",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "run",
       "label": "Assembly trace, with the tray running"
      },
      {
       "kind": "phase",
       "value": "service",
       "label": "Assembly trace, with one module pulled"
      }
     ]
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "port": 5274,
     "pageTitle": "NVIDIA Co-Packaged Optics Switch",
     "trace": "lightpath",
     "name": {
      "standard": "Quantum-X Photonics: a switch with nothing plugged into its front",
      "novice": "Quantum-X Photonics: a network switch with no plug-in parts"
     },
     "note": {
      "standard": "The tray's network cables leave through its faceplate and reach a switch. On that switch every port used to end in a pluggable transceiver. This twin removes them, follows one bit to the fibre, and then breaks two things to show where the repair went.",
      "novice": "The shelf's network cables run to a switch. On a switch, each cable used to plug into its own small module that turns electrical signals into light. This model removes those modules, follows one signal out to the cable, and then breaks two parts to show how each gets fixed."
     },
     "links": [
      {
       "kind": "tour",
       "id": "transceiver-deleted",
       "label": "Guided tour, where the transceiver is deleted",
       "lockedLabel": "Guided tour, at the faceplate",
       "how": {
        "standard": "The link opens the tour part-way through. Press Previous to reach the first beat, where the terms are introduced.",
        "novice": "The link opens the tour in the middle. Press Previous until the first beat and watch it through; the earlier beats explain the words this one uses."
       }
      },
      {
       "kind": "phase",
       "value": "enginefault",
       "label": "Light path, when an optical sub-assembly fails"
      }
     ]
    }
   ],
   "predict": {
    "q": {
     "standard": "One megawatt enters a rack's busbar. Distributed at 54 V that is about 18,500 A. Carry the same megawatt at 800 V: what does the busbar current become?",
     "novice": "A rack takes in one megawatt of power. At today's 54 volts, its power bar has to carry about 18,500 amps. If the same megawatt arrives at 800 volts instead, how many amps does the bar carry?"
    },
    "options": [
     {
      "standard": "About the same: the megawatt has not changed",
      "novice": "About the same, because the power is the same"
     },
     {
      "standard": "About 5,000 A",
      "novice": "About 5,000 amps"
     },
     {
      "standard": "1,250 A",
      "novice": "1,250 amps"
     }
    ],
    "answer": 2,
    "reveal": {
     "standard": "1,250 A, against 18,518.5 A: current is power over voltage, and 800 over 54 is about 14.8. This number is arithmetic, not a measurement, which is why it can carry a prediction. What follows from it is partly the twin's: at one illustrative current density the busbar pair needs 14.9 kg of copper against 221.2 kg (NVIDIA's own claim for the 54 V case is up to 200 kg per megawatt rack), the path has 3 conversion stages against 5, and no AC-to-DC conversion happens inside the rack where the 54 V design has one. The stage efficiencies, and so the grid-side watts, are illustrative, and the architecture is announced, not in volume service.",
     "novice": "1,250 amps instead of 18,518.5. Amps are watts divided by volts, and 800 volts is about 14.8 times 54. This is plain arithmetic, which is why it is safe to predict. Some of what follows is the model's own estimate: the power bars need 14.9 kg of copper instead of 221.2 kg (NVIDIA's own figure for today's design is up to 200 kg), the power is converted 3 times on the way instead of 5, and none of the converting from mains-type power happens inside the rack. How much is lost at each conversion is an example, and this whole design has been announced but is not yet in normal use."
    },
    "cite": [
     "NvidiaKyber800VDC/backend/tests/test_engine.py::test_the_same_megawatt_needs_1250_amps_not_18519",
     "NvidiaKyber800VDC/backend/tests/test_engine.py::test_busbar_current_is_power_over_voltage_on_every_step",
     "NvidiaKyber800VDC/backend/tests/test_engine.py::test_copper_scales_with_current_at_one_current_density"
    ]
   },
   "checks": [
    {
     "q": {
      "standard": "Before any load flows, where does the power path dwell, and what does the bus read there?",
      "novice": "Before any power is used, which stage of the power path takes longest, and what does the power bar read at that point?"
     },
     "a": {
      "standard": "On the insulation check and precharge: the bus reads 800 V and the busbar carries 0 W. Direct current has no zero crossing to help a breaker interrupt it, so the path proves its insulation before anything draws, and no load appears until the bus is verified and live. That stage is the trace's longest by its own cost; the durations are illustrative.",
      "novice": "The safety check. The bar reads 800 volts and carries 0 watts. Steady (direct) current at this voltage is harder to switch off safely than ordinary mains power, so the system proves its insulation is sound before anything is allowed to draw power. It is the longest stage; the times are examples."
     },
     "cite": [
      "NvidiaKyber800VDC/backend/tests/test_engine.py::test_no_load_before_the_bus_is_verified_and_live",
      "NvidiaKyber800VDC/backend/tests/test_engine.py::test_the_protection_check_is_the_unique_longest_stage",
      "NvidiaKyber800VDC/backend/tests/test_engine.py::test_no_ac_to_dc_conversion_happens_inside_the_rack"
     ]
    },
    {
     "q": {
      "standard": "A 20 kW rack is filled with Grace nodes. How many fit, how many would fit with the memory in DIMMs, and what does a memory fault cost?",
      "novice": "A rack limited to 20 kilowatts is filled with Grace servers. How many fit? How many would fit if the memory were ordinary plug-in sticks? And what does a memory fault cost?"
     },
     "a": {
      "standard": "Thirty-three against 27: on-module memory draws 32 W a node where the DIMM build draws 160 W, so a node is 600 W against 728 W, and a 34th node is refused. The one-fifth memory power is NVIDIA's claim and the node's other watts are illustrative. The cost is in the repair: with 0 DIMM slots the twin replaces the whole module, 480 GB and 144 cores together, in 120 minutes against 20 for one DIMM. That repair is the twin's what-if, not a reported event. NVIDIA's datasheet says the co-packaged memory needs no field service, and the twin quotes it beside the swap.",
      "novice": "33, against 27. Memory built onto the module uses 32 W per server where plug-in sticks would use 160 W, so each server uses 600 W instead of 728 W; a 34th would go over the limit and is refused. That the built-in memory uses a fifth of the power is NVIDIA's claim; the other watts are examples. The cost shows up when memory fails. With no slots, the model swaps the entire module — 480 GB of memory and 144 processor cores together — taking 120 minutes instead of 20 for one stick. That repair is a what-if the model made up: NVIDIA's datasheet says this memory needs no servicing in the field, and the model quotes that too."
     },
     "cite": [
      "NvidiaGraceCPU/backend/tests/test_engine.py::test_nodes_within_budget_is_computed_and_maximal_for_both",
      "NvidiaGraceCPU/backend/tests/test_engine.py::test_the_fill_reaches_the_computed_count_and_one_more_is_refused",
      "NvidiaGraceCPU/backend/tests/test_engine.py::test_the_swap_replaces_everything_on_the_module_and_the_counterfactual_one_dimm"
     ]
    },
    {
     "q": {
      "standard": "How many cables are inside the running tray, and is the tray cable-free?",
      "novice": "How many cables are inside the working shelf? And does that mean the shelf has no cables at all?"
     },
     "a": {
      "standard": "Zero inside, on every step, counted from the joins of its 10 internal mates, an IO mate and a liquid mate for each of five modules; the same modules cabled the older way need 10 cables and 10 hoses on the twin's rule, a floor that leaves out power wiring. It is not cable-free at its edge: 4 blind mates to the rack and 9 network cables on the faceplate are counted apart. Service shows the gain: pulling a front bay disturbs 2 mates against 2 cables and 2 hoses, and takes 40 seconds against 980. “Cable-free, hose-free and fanless” is NVIDIA's claim. The part list is the example fanless tray in NVIDIA's MGX 1.2 specification at the Open Compute Project, which does not name Vera Rubin; the times are illustrative.",
      "novice": "None inside, at every step. Each of the shelf's five modules plugs straight into a board at the back twice, once for signals and once for coolant, so there are 10 plug-together joins and no cables. The same parts wired the old way would need at least 10 cables and 10 hoses. But the shelf still has cables at its edge: 4 push-in connections to the rack and 9 network cables on its front, counted separately. Repair shows the benefit: pulling one front module disturbs 2 joins, where the wired way would mean undoing 2 cables and 2 hoses. “Cable-free” is NVIDIA's own claim. The list of parts follows an example tray in a design document NVIDIA published, which does not name Vera Rubin, and the times are examples."
     },
     "cite": [
      "NvidiaVeraRubinNVL72/backend/tests/test_engine.py::test_no_cable_is_ever_inside_the_tray",
      "NvidiaVeraRubinNVL72/backend/tests/test_engine.py::test_the_edge_is_counted_apart_and_is_not_cable_free",
      "NvidiaVeraRubinNVL72/backend/tests/test_engine.py::test_service_disturbs_only_the_failed_module_and_its_two_mates"
     ]
    },
    {
     "q": {
      "standard": "The co-packaged switch has 0 pluggable transceivers where the older build has 72. What do its two failures cost?",
      "novice": "The new switch has 0 plug-in modules where the old kind has 72. What happens when something in it breaks?"
     },
     "a": {
      "standard": "A laser module fails and 8 ports go dark where the pluggable build loses 2, but the swap is still at the faceplate. An optical sub-assembly fails and 6 ports go dark, and this time the repair is not at the faceplate at all: the part is on the switch package, inside a liquid-cooled chassis. Fewer parts, each with a larger blast radius, and one repair moved out of reach. The laser swap follows NVIDIA's hardware manual. The sub-assembly repair is the twin's reading: the manual lists no field replacement for anything on the package, and no source describes one.",
      "novice": "Two different things. If a laser unit fails, 8 connections go dark (the old kind would lose 2), but it can still be swapped from the front. If one of the built-in light parts fails, 6 connections go dark and it cannot be swapped from the front at all: it is deep inside a sealed, liquid-cooled box. Fewer parts, but each failure takes out more, and one repair has become much harder. The laser swap follows NVIDIA's manual. What happens for the built-in part is the model's reading: the manual describes no way to replace it on site."
     },
     "cite": [
      "NvidiaQuantumXPhotonics/backend/tests/test_engine.py::test_no_step_has_a_pluggable_transceiver",
      "NvidiaQuantumXPhotonics/backend/tests/test_engine.py::test_the_two_failures_are_the_cost_and_both_halves_are_shown",
      "NvidiaQuantumXPhotonics/backend/tests/test_engine.py::test_the_sub_assembly_is_not_among_the_documented_frus"
     ]
    }
   ],
   "pins": [
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "busbar_watts",
     "value": 1000000
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "busbar_amps",
     "value": 1250.0
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "cf_busbar_amps",
     "value": 18518.5
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "busbar_copper_kg",
     "value": 14.9
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "cf_busbar_copper_kg",
     "value": 221.2
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "conversion_stages",
     "value": 3
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "cf_conversion_stages",
     "value": 5
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "in_rack_ac_dc_conversions",
     "value": 0
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 7,
     "field": "cf_in_rack_ac_dc_conversions",
     "value": 1
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 3,
     "field": "bus_volts",
     "value": 800
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 3,
     "field": "busbar_watts",
     "value": 0
    },
    {
     "twin": "NvidiaKyber800VDC",
     "step": 3,
     "field": "phase",
     "value": "protect"
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 5,
     "field": "budget_watts",
     "value": 20000
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 5,
     "field": "nodes_online",
     "value": 33
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 5,
     "field": "cf_nodes_online",
     "value": 27
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 4,
     "field": "memory_watts",
     "value": 32
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 4,
     "field": "cf_memory_watts",
     "value": 160
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 4,
     "field": "node_watts",
     "value": 600
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 4,
     "field": "cf_node_watts",
     "value": 728
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 8,
     "field": "dimm_slots",
     "value": 0
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 8,
     "field": "memory_replaced_gb",
     "value": 480
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 8,
     "field": "cores_replaced_with_memory",
     "value": 144
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 8,
     "field": "service_minutes",
     "value": 120
    },
    {
     "twin": "NvidiaGraceCPU",
     "step": 8,
     "field": "cf_service_minutes",
     "value": 20
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 7,
     "field": "internal_cables_in_tray",
     "value": 0
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 7,
     "field": "internal_mates",
     "value": 10
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 7,
     "field": "cf_internal_cables",
     "value": 10
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 7,
     "field": "cf_internal_hoses",
     "value": 10
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 7,
     "field": "edge_mates",
     "value": 4
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 7,
     "field": "faceplate_cables",
     "value": 9
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 9,
     "field": "mates_disturbed",
     "value": 2
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 9,
     "field": "cf_cables_disturbed",
     "value": 2
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "step": 9,
     "field": "cf_hoses_disturbed",
     "value": 2
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "step": 5,
     "field": "pluggable_transceivers",
     "value": 0
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "step": 5,
     "field": "cf_pluggable_transceivers",
     "value": 72
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "step": 8,
     "field": "ports_down",
     "value": 8
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "step": 8,
     "field": "cf_ports_down",
     "value": 2
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "step": 8,
     "field": "repair_at_faceplate",
     "value": true
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "step": 9,
     "field": "ports_down",
     "value": 6
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "step": 9,
     "field": "repair_at_faceplate",
     "value": false
    }
   ],
   "lab": {
    "twin": "NvidiaKyber800VDC",
    "port": 5276,
    "id": "fewer-amps-less-copper",
    "title": "Fewer amps, less copper",
    "difficulty": 1,
    "label": "Open the lab: Fewer amps, less copper",
    "goal": {
     "standard": "Start with the megawatt on a 54 V busbar. Raise the distribution voltage until the busbar carries the same megawatt within the current limit, then use as little copper as you can.",
     "novice": "The rack's power starts out travelling at 54 volts, which needs a huge current and very thick copper bars. Change the voltage so the same power needs far fewer amps and far less copper."
    },
    "lever": {
     "standard": "The lever is the distribution voltage: current is power divided by voltage, and the busbar's copper follows the current.",
     "novice": "The thing to change is the voltage. A higher voltage carries the same power with a smaller current, and thinner bars."
    },
    "how": {
     "standard": "Open the Labs tab in the app, pick this lab and read its goal and constraints. Set the inputs in the panel, and the map and telemetry below replay your scenario through the same pure engine. Run and grade scores the trace: every constraint is measured from the run, not taken on trust, so an idle system cannot pass. Thresholds and scores are illustrative.",
     "novice": "In the app, open the tab called Labs and choose this lab. It states a goal and some rules. Change the numbers in the panel, and the picture underneath replays what your settings do. Then press Run and grade. The app checks what actually happened in the run, so you cannot pass by doing nothing. Change one setting at a time and grade again. The pass marks are made up for teaching, not measurements."
    },
    "cite": [
     "NvidiaKyber800VDC/backend/tests/test_labs.py::test_lab_invariants",
     "NvidiaKyber800VDC/backend/tests/test_labs.py::test_lab_one_turns_on_current_and_copper_falling_with_voltage"
    ]
   },
   "bridge": {
    "text": {
     "standard": "That is the NVIDIA layer from one connector to one megawatt. The Dell twins assemble these parts into systems: the course's GPU-server, liquid-loop and AI-factory modules are where this rack is powered, cooled and fed. Return to the course home to pick one.",
     "novice": "That is NVIDIA's part of the story, from one plug to a whole megawatt. The Dell models build these parts into complete systems, and the main course shows how such a rack is powered, cooled and kept supplied with data. Go back to the course home to choose one."
    },
    "next": null
   },
   "failures": [
    {
     "twin": "NvidiaKyber800VDC",
     "port": 5276,
     "trace": "powerpath",
     "name": "Kyber 800 V DC: a rectifier trips at full load",
     "scenario": "rectifier-trips",
     "at": {
      "kind": "phase",
      "value": "shed"
     },
     "label": "Rectifier-trip trace, paused as the rack sheds load",
     "q": {
      "standard": "The rack is at full load, 1,000,000 W on the 800 V busbar, fed by 4 equal rectifier modules with no spare. One trips. For the first seconds, storage on the bus fills the gap. When that is spent, what happens to the power delivered to the chips, and does the loss ledger still close?",
      "novice": "The rack is running flat out. Its power comes through 4 converter units that turn grid power into 800 volts, and there is no spare. One of them switches itself off. For a few seconds a battery on the 800 volt line makes up the difference. When the battery is used up, what happens?"
     },
     "options": [
      "Delivered power is unchanged: the remaining modules carry the load",
      "The rack goes dark",
      "The rack sheds a quarter of its load, and every watt is still accounted for"
     ],
     "answer": 2,
     "a": {
      "standard": "The rack sheds. With 3 of 4 modules online the plant can put 750,000 W on the busbar. During the ride-through, bus storage supplies 250,000 W and delivered power holds at 896,768 W; then the load drops and delivered power falls to 672,619 W, which is 224,149 W less, a stated amount. Busbar current falls from 1,250 A to 937.5 A, where 54 V would still need 13,888.9 A for the same power. Grid plus storage equals delivered plus loss on every step, so ledgerGapWatts is 0 throughout. Storage directly on the 800 V bus is in NVIDIA's white paper; that it carries a tripped module's share, four modules with no spare, the load shed and every timing are the twin's reading. A real plant would normally carry a spare module and the trip would cost nothing, and the twin's own copy says so.",
      "novice": "The rack slows itself down by a quarter. With 3 of the 4 converter units working, there is only enough power for three quarters of the load, so the chips get 224,149 watts less than before. Nothing goes dark, and the battery gave the rack time to slow down in an orderly way. The sums still balance at every moment: power in from the grid and the battery equals power delivered plus power lost as heat. NVIDIA has published the idea of a battery on the 800 volt line; the rest of this story is the model's reading. A real site would usually have a spare converter, and losing one would cost nothing."
     },
     "cite": [
      "NvidiaKyber800VDC/backend/tests/test_scenarios.py::test_every_stage_ledger_still_closes_on_every_step",
      "NvidiaKyber800VDC/backend/tests/test_scenarios.py::test_delivered_power_falls_by_a_stated_amount",
      "NvidiaKyber800VDC/backend/tests/test_scenarios.py::test_storage_fills_exactly_the_gap_and_only_while_the_rack_is_at_full_load",
      "NvidiaKyber800VDC/backend/tests/test_scenarios.py::test_the_trip_is_real_and_happens_at_full_load"
     ],
     "pins": [
      {
       "step": 0,
       "field": "busbarWatts",
       "value": 1000000
      },
      {
       "step": 0,
       "field": "busVolts",
       "value": 800
      },
      {
       "step": 0,
       "field": "rectifierModulesTotal",
       "value": 4
      },
      {
       "step": 4,
       "field": "rectifierModulesOnline",
       "value": 3
      },
      {
       "step": 3,
       "field": "busbarWatts",
       "value": 750000
      },
      {
       "step": 1,
       "field": "storageWatts",
       "value": 250000
      },
      {
       "step": 2,
       "field": "deliveredWatts",
       "value": 896768
      },
      {
       "step": 3,
       "field": "deliveredWatts",
       "value": 672619
      },
      {
       "step": 3,
       "field": "deliveredShortfallWatts",
       "value": 224149
      },
      {
       "step": 0,
       "field": "busbarAmps",
       "value": 1250.0
      },
      {
       "step": 3,
       "field": "busbarAmps",
       "value": 937.5
      },
      {
       "step": 3,
       "field": "cfBusbarAmps",
       "value": 13888.9
      },
      {
       "agg": "max",
       "field": "ledgerGapWatts",
       "value": 0
      }
     ]
    },
    {
     "twin": "NvidiaGraceCPU",
     "port": 5275,
     "trace": "watts",
     "name": "Grace: a memory fault on the module",
     "scenario": "memory-fault-on-module",
     "at": {
      "kind": "phase",
      "value": "swap"
     },
     "label": "Memory-fault trace, paused during the module swap",
     "q": {
      "standard": "The memory is on the module with the processors, and there are 0 DIMM slots. A memory device fails in one node of a full rack and the module works around it. A second fault is more than it can absorb. What is replaced, and does the fault change how many nodes fit the rack's power budget?",
      "novice": "In these servers the memory is fixed to the same board as the processors; there are no sticks of memory to pull out. A memory chip fails in one server of a full rack, and the board works around it. Then a second one fails, and it cannot. What has to be replaced? And does the rack now hold fewer servers?"
     },
     "options": [
      "The failed memory device; the budget is unchanged",
      "The whole module, memory and cores together; the budget arithmetic is unchanged",
      "The whole module, and the rack must run one node fewer from then on"
     ],
     "answer": 1,
     "a": {
      "standard": "The whole module: 480 GB of memory and 144 cores leave for one bad device, and the node is out for 120 minutes, where a node with DIMMs would lose 24 GB, 0 cores and 20 minutes. The first fault costs nothing (0 GB replaced, 33 nodes still at load), which is NVIDIA's datasheet claim played as written. During the swap 32 nodes are at load and the rack draws 19,200 W. The budget arithmetic does not move: 33 nodes fit the budget on every step, 27 with DIMMs, and the rack returns to 19,800 W. A fault changes how many nodes are working, not how many fit. A fault beyond what the module absorbs, and the swap itself, are the twin's reading: NVIDIA describes neither and publishes no field-replacement procedure. Timings are illustrative and no failure rate is quoted.",
      "novice": "The whole board: all 480 GB of memory and all 144 processor cores, for one bad chip. The server is out of action for about two hours. In an ordinary server you would pull out one stick of memory in about twenty minutes. The first failure cost nothing, as NVIDIA says it should. The rack still has room and power for 33 of these servers, the same as before: a fault changes how many are working for a while, not how many fit. That is the trade these servers make: they use less power, so more fit in a rack, and a memory fault costs more when it happens. NVIDIA does not describe a failure like the second one; that part is this model's reading."
     },
     "cite": [
      "NvidiaGraceCPU/backend/tests/test_scenarios.py::test_the_replaced_unit_is_the_whole_module",
      "NvidiaGraceCPU/backend/tests/test_scenarios.py::test_the_rack_budget_arithmetic_is_unchanged_on_every_step",
      "NvidiaGraceCPU/backend/tests/test_scenarios.py::test_the_first_fault_is_absorbed_and_nothing_is_replaced",
      "NvidiaGraceCPU/backend/tests/test_scenarios.py::test_the_second_fault_takes_one_node_out_and_only_one"
     ],
     "pins": [
      {
       "agg": "max",
       "field": "dimmSlots",
       "value": 0
      },
      {
       "step": 3,
       "field": "memoryReplacedGb",
       "value": 480
      },
      {
       "step": 3,
       "field": "coresReplacedWithMemory",
       "value": 144
      },
      {
       "step": 3,
       "field": "serviceMinutes",
       "value": 120
      },
      {
       "step": 3,
       "field": "cfMemoryReplacedGb",
       "value": 24
      },
      {
       "step": 3,
       "field": "cfCoresReplacedWithMemory",
       "value": 0
      },
      {
       "step": 3,
       "field": "cfServiceMinutes",
       "value": 20
      },
      {
       "step": 1,
       "field": "memoryReplacedGb",
       "value": 0
      },
      {
       "step": 1,
       "field": "nodesOnline",
       "value": 33
      },
      {
       "step": 3,
       "field": "nodesOnline",
       "value": 32
      },
      {
       "step": 3,
       "field": "rackWatts",
       "value": 19200
      },
      {
       "step": 0,
       "field": "nodesWithinBudget",
       "value": 33
      },
      {
       "step": 3,
       "field": "nodesWithinBudget",
       "value": 33
      },
      {
       "step": 3,
       "field": "cfNodesWithinBudget",
       "value": 27
      },
      {
       "step": 4,
       "field": "rackWatts",
       "value": 19800
      }
     ]
    },
    {
     "twin": "NvidiaVeraRubinNVL72",
     "port": 5277,
     "trace": "assemble",
     "name": "Vera Rubin NVL72: a module that is not seated",
     "scenario": "module-not-seated",
     "at": {
      "kind": "phase",
      "value": "check-fails"
     },
     "label": "Not-seated trace, paused at the failed mate check",
     "q": {
      "standard": "Every module in the tray blind-mates to the midplane, so a joint that has not closed cannot be seen. One front bay module stops a few millimetres short. The whole-tray check runs. What does it find, and what happens to main power?",
      "novice": "Every part in this tray plugs into a board at the back, where you cannot see the plug meet the socket. One front module, holding four network cards, is pushed in a few millimetres short. The tray is tested before it is switched on. What does the test find, and is the tray switched on?"
     },
     "options": [
      "It passes: the other mates carry the tray",
      "It finds 4 of 5 modules, main power is held, and the fix is a reseat",
      "It finds 4 of 5 modules, and a jumper cable is fitted round the joint"
     ],
     "answer": 1,
     "a": {
      "standard": "The check detects 4 modules of 5 and verifies 8 mates of 10, and fails. Main power is not applied, and the tray is not marked tested, until a check passes. The fix is to pull the module and seat it again: 40 seconds, where the same reseat in a cabled tray would take 980, then a second full check, 2 in all, with the tray passing at 2,560 seconds on the clock. Nobody runs a cable round the joint, so internalCablesInTray is 0 on every step. The price of blind mating is that the joint you cannot see has to be tested for, and here the test costs far more time than the repair. All of this is illustrative: NVIDIA documents the cable-free tray and has not published how these trays are tested.",
      "novice": "The test finds 4 of the 5 modules and fails. The tray is not switched on and does not go to the rack until the test passes. The fix takes 40 seconds: pull the module out and push it all the way in. Then the whole test is run again. Nobody adds a cable to get round the bad connection, so the number of cables inside the tray stays at zero. Hidden plugs save a great deal of wiring, and the cost is that you must test for the connection you cannot see. Here the testing takes much longer than the repair. NVIDIA has not published how it tests these trays, so this whole sequence is an illustration."
     },
     "cite": [
      "NvidiaVeraRubinNVL72/backend/tests/test_scenarios.py::test_the_tray_does_not_power_or_leave_the_bench_with_a_mate_missing",
      "NvidiaVeraRubinNVL72/backend/tests/test_scenarios.py::test_no_cable_is_added_to_work_around_it",
      "NvidiaVeraRubinNVL72/backend/tests/test_scenarios.py::test_the_missing_mate_is_counted_from_the_connection_ledger",
      "NvidiaVeraRubinNVL72/backend/tests/test_scenarios.py::test_the_check_finds_it_and_fails",
      "NvidiaVeraRubinNVL72/backend/tests/test_scenarios.py::test_the_fix_is_one_reseat_and_every_mate_is_made_once"
     ],
     "pins": [
      {
       "step": 4,
       "field": "modulesDetected",
       "value": 4
      },
      {
       "step": 4,
       "field": "modulesExpected",
       "value": 5
      },
      {
       "step": 4,
       "field": "matesVerified",
       "value": 8
      },
      {
       "step": 4,
       "field": "matesExpected",
       "value": 10
      },
      {
       "step": 4,
       "field": "mainPowerApplied",
       "value": false
      },
      {
       "step": 6,
       "field": "mainPowerApplied",
       "value": false
      },
      {
       "step": 6,
       "field": "trayTested",
       "value": false
      },
      {
       "step": 7,
       "field": "trayTested",
       "value": true
      },
      {
       "step": 6,
       "field": "serviceSeconds",
       "value": 40
      },
      {
       "step": 6,
       "field": "cfServiceSeconds",
       "value": 980
      },
      {
       "step": 7,
       "field": "checksRun",
       "value": 2
      },
      {
       "step": 7,
       "field": "elapsedSeconds",
       "value": 2560
      },
      {
       "agg": "max",
       "field": "internalCablesInTray",
       "value": 0
      }
     ]
    },
    {
     "twin": "NvidiaQuantumXPhotonics",
     "port": 5274,
     "trace": "lightpath",
     "name": "Quantum-X Photonics: a laser source fails",
     "scenario": "laser-source-fails",
     "at": {
      "kind": "phase",
      "value": "servicecall"
     },
     "label": "Laser-failure trace, paused when service arrives",
     "q": {
      "standard": "The lasers are not inside the switch: they sit in modules in the faceplate, each feeding several ports. One laser module stops emitting. Compared with one failed pluggable transceiver in the older build, how many ports go dark, and where is the repair done?",
      "novice": "This switch has no plug-in parts on its ports. Its light comes from laser units on the front panel, and each unit lights several ports. One laser unit stops working. Compared with one plug-in part failing on an older switch, how many ports go dark? And where does the repair happen?"
     },
     "options": [
      "Fewer ports, repaired inside the chassis",
      "The same number of ports, repaired at the faceplate",
      "Four times as many ports, repaired at the faceplate with the switch running"
     ],
     "answer": 2,
     "a": {
      "standard": "8 ports go dark where the pluggable build would lose 2: each of the module's lasers lights one connector, so 136 of the 144 ports stay up. The repair is at the faceplate on every step, and the sealed, liquid-cooled inside is never opened. But the owner does not pull the module: the manual requires NVIDIA service, and the wait is most of the outage, 1,960 port-minutes by the time service arrives and 2,136 in all. The swap leaves the slot empty for 15 minutes, and all 144 ports return. Co-packaged optics delete the transceiver and move its failure to a shared part: fewer things to fail, and more ports behind each. Faceplate replacement with the system powered, and the service requirement, are from NVIDIA's manual; that the ports stay dark for the whole wait, which module fails and every time on the clock are the twin's reading.",
      "novice": "8 ports go dark, where the older switch would lose 2. The other 136 keep working. The repair is done at the front of the switch while it is running, and the sealed inside is never opened. But the owner is not allowed to do it: NVIDIA's manual says NVIDIA's technician must, and most of the outage is spent waiting for that visit. When the unit is changed, all 144 ports come back. So the new design has fewer parts that can fail, and each failure takes more ports with it. The repair at the front panel and the rule about NVIDIA's technician are from the manual; how long the wait is, and that the ports stay dark throughout, are this model's reading."
     },
     "cite": [
      "NvidiaQuantumXPhotonics/backend/tests/test_scenarios.py::test_the_repair_is_at_the_faceplate_on_every_step",
      "NvidiaQuantumXPhotonics/backend/tests/test_scenarios.py::test_no_step_reaches_inside_the_chassis",
      "NvidiaQuantumXPhotonics/backend/tests/test_scenarios.py::test_the_affected_ports_are_counted",
      "NvidiaQuantumXPhotonics/backend/tests/test_scenarios.py::test_the_outage_ledger_is_ports_down_times_minutes_down",
      "NvidiaQuantumXPhotonics/backend/tests/test_scenarios.py::test_the_slot_is_never_empty_past_the_manuals_limit"
     ],
     "pins": [
      {
       "step": 3,
       "field": "portsDown",
       "value": 8
      },
      {
       "step": 3,
       "field": "cfPortsDown",
       "value": 2
      },
      {
       "step": 3,
       "field": "portsUp",
       "value": 136
      },
      {
       "step": 0,
       "field": "portsUp",
       "value": 144
      },
      {
       "step": 8,
       "field": "portsUp",
       "value": 144
      },
      {
       "step": 3,
       "field": "repairAtFaceplate",
       "value": true
      },
      {
       "step": 5,
       "field": "repairAtFaceplate",
       "value": true
      },
      {
       "step": 3,
       "field": "portMinutesLost",
       "value": 1960
      },
      {
       "step": 8,
       "field": "portMinutesLost",
       "value": 2136
      },
      {
       "step": 8,
       "field": "slotEmptyMinutes",
       "value": 15
      },
      {
       "agg": "max",
       "field": "pluggableTransceivers",
       "value": 0
      }
     ]
    }
   ]
  }
 ],
 "tracks": [
  {
   "id": "full",
   "title": "The whole course",
   "for": "Anyone, in order",
   "time": "6 to 8 hours",
   "steps": [
    {
     "module": "M1"
    },
    {
     "module": "M2"
    },
    {
     "module": "M3"
    },
    {
     "module": "M4"
    },
    {
     "module": "M5"
    },
    {
     "module": "M6"
    },
    {
     "module": "M7"
    },
    {
     "module": "M8"
    },
    {
     "module": "M9"
    },
    {
     "module": "M10"
    },
    {
     "module": "M11"
    },
    {
     "module": "M12"
    }
   ]
  },
  {
   "id": "ai-infrastructure",
   "title": "AI infrastructure",
   "for": "Architects building GPU clusters",
   "time": "3 hours",
   "steps": [
    {
     "module": "M1"
    },
    {
     "module": "M4"
    },
    {
     "module": "M5"
    },
    {
     "module": "M7",
     "only": [
      "DellExascale"
     ]
    },
    {
     "module": "M8"
    },
    {
     "module": "M12"
    }
   ]
  },
  {
   "id": "storage-admin",
   "title": "Storage and backup",
   "for": "Storage and backup administrators",
   "time": "3 hours",
   "steps": [
    {
     "module": "M6"
    },
    {
     "module": "M7"
    },
    {
     "module": "M9"
    },
    {
     "module": "M10",
     "only": [
      "DellCloudIQ"
     ]
    },
    {
     "module": "M12",
     "only": [
      "PhysicsAIFactory"
     ]
    },
    {
     "module": "E4"
    }
   ]
  },
  {
   "id": "datacenter-facilities",
   "title": "Power and cooling",
   "for": "Facilities, power and cooling teams",
   "time": "2 hours",
   "steps": [
    {
     "module": "M2"
    },
    {
     "module": "M3"
    },
    {
     "module": "M4",
     "only": [
      "DellPowerEdgeXE9712"
     ]
    },
    {
     "module": "M5"
    },
    {
     "module": "E1"
    },
    {
     "module": "M12",
     "only": [
      "PhysicsAIFactory"
     ]
    }
   ]
  },
  {
   "id": "security",
   "title": "Security and resilience",
   "for": "Security and resilience teams",
   "time": "2 hours",
   "steps": [
    {
     "module": "M2",
     "only": [
      "DellIDRAC"
     ]
    },
    {
     "module": "M9"
    },
    {
     "module": "M10",
     "only": [
      "DellNativeEdge"
     ]
    },
    {
     "module": "M8",
     "only": [
      "PhysicsFabric"
     ]
    }
   ]
  },
  {
   "id": "operations",
   "title": "Platform operations",
   "for": "Platform and operations teams",
   "time": "2 hours",
   "steps": [
    {
     "module": "M2"
    },
    {
     "module": "M7",
     "only": [
      "DellPowerScale"
     ]
    },
    {
     "module": "M9",
     "only": [
      "DellPowerProtect"
     ]
    },
    {
     "module": "M10"
    }
   ]
  },
  {
   "id": "executive-overview",
   "title": "The short version",
   "for": "Decision makers",
   "time": "45 minutes",
   "predictOnly": true,
   "register": "novice",
   "steps": [
    {
     "module": "M1"
    },
    {
     "module": "M4"
    },
    {
     "module": "M7"
    },
    {
     "module": "M9"
    },
    {
     "module": "M12"
    }
   ]
  },
  {
   "id": "what-goes-wrong",
   "title": "What goes wrong",
   "for": "Operators and anyone on call",
   "time": "4 to 5 hours",
   "failuresOnly": true,
   "steps": [
    {
     "module": "M2",
     "only": [
      "DellIDRAC"
     ]
    },
    {
     "module": "M4",
     "only": [
      "DellPowerEdgeXE9712"
     ]
    },
    {
     "module": "M5",
     "only": [
      "DellIR7000"
     ]
    },
    {
     "module": "M6",
     "only": [
      "DellPowerStore"
     ]
    },
    {
     "module": "M8",
     "only": [
      "DellPowerSwitchSN6000"
     ]
    },
    {
     "module": "M9",
     "only": [
      "DellPowerProtect",
      "DellCyberDetect"
     ]
    },
    {
     "module": "M10",
     "only": [
      "DellCloudIQ",
      "DellVxRail",
      "DellNativeEdge"
     ]
    },
    {
     "module": "E6",
     "only": [
      "DellAlienware"
     ]
    },
    {
     "module": "N1",
     "only": [
      "NvidiaGeForceRTX5090"
     ]
    },
    {
     "module": "N2",
     "only": [
      "NvidiaReflex",
      "NvidiaDLSS",
      "NvidiaGSync",
      "NvidiaGeForceNOW"
     ]
    },
    {
     "module": "N3",
     "only": [
      "NvidiaMIG",
      "NvidiaRunAI"
     ]
    },
    {
     "module": "N4",
     "only": [
      "NvidiaTriton",
      "NvidiaNIM"
     ]
    },
    {
     "module": "N5",
     "only": [
      "NvidiaOmniverse"
     ]
    },
    {
     "module": "N6",
     "only": [
      "NvidiaJetsonAGXThor",
      "NvidiaJetsonOrinNanoSuper",
      "NvidiaIGX",
      "NvidiaDRIVEHyperion"
     ]
    },
    {
     "module": "N7",
     "only": [
      "NvidiaConnectX8",
      "NvidiaBlueField3"
     ]
    },
    {
     "module": "N8",
     "only": [
      "NvidiaKyber800VDC",
      "NvidiaGraceCPU",
      "NvidiaVeraRubinNVL72",
      "NvidiaQuantumXPhotonics"
     ]
    }
   ]
  },
  {
   "id": "nvidia",
   "title": "The NVIDIA stack",
   "for": "Anyone who wants the GPU-software layer, from one card to one megawatt",
   "time": "3 to 4 hours",
   "steps": [
    {
     "module": "N1"
    },
    {
     "module": "N2"
    },
    {
     "module": "N3"
    },
    {
     "module": "N4"
    },
    {
     "module": "N5"
    },
    {
     "module": "N6"
    },
    {
     "module": "N7"
    },
    {
     "module": "N8"
    }
   ]
  },
  {
   "id": "electives",
   "title": "Electives",
   "for": "Anyone who has finished a track",
   "time": "10 to 30 minutes each",
   "steps": [
    {
     "module": "E1"
    },
    {
     "module": "E2"
    },
    {
     "module": "E3"
    },
    {
     "module": "E4"
    },
    {
     "module": "E5"
    },
    {
     "module": "E6"
    },
    {
     "module": "E7"
    },
    {
     "module": "N1"
    },
    {
     "module": "N2"
    },
    {
     "module": "N3"
    },
    {
     "module": "N4"
    },
    {
     "module": "N5"
    },
    {
     "module": "N6"
    },
    {
     "module": "N7"
    },
    {
     "module": "N8"
    }
   ]
  },
  {
   "id": "labs",
   "title": "Labs",
   "for": "Readers who want to be graded, not narrated",
   "time": "4 hours",
   "labsOnly": true,
   "steps": [
    {
     "module": "M3"
    },
    {
     "module": "M4"
    },
    {
     "module": "M5"
    },
    {
     "module": "M6"
    },
    {
     "module": "M7"
    },
    {
     "module": "M8"
    },
    {
     "module": "M9"
    },
    {
     "module": "M10"
    },
    {
     "module": "M11"
    },
    {
     "module": "M12"
    },
    {
     "module": "E1"
    },
    {
     "module": "E2"
    },
    {
     "module": "E3"
    },
    {
     "module": "E4"
    },
    {
     "module": "E6"
    },
    {
     "module": "E7"
    },
    {
     "module": "N2"
    },
    {
     "module": "N3"
    },
    {
     "module": "N4"
    },
    {
     "module": "N8"
    }
   ]
  }
 ]
};
