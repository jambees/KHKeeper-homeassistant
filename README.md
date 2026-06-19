***KH Keeper Home Assistant Integration***

This is a repo for a home assistant custom integration for the Reef Factory KH Keeper/KH Keeper Plus KH monitoring devices for reef aquariums.

This is my first attempt to write a home assistant integration and at present it probably doesn't comply with a number of coding stanrdard for integrations. Ultimately my goal is to get this improved to the point where it can be published as a HACS integration.

To use this integration at present you'll need to deploy it manually by creating a khkeeper subfolder in your home assistant config/custom_components folder and then place all the files in this repo inside that khkeeper folder.

You will need to restart Home Assistant and then add integration and select KH Keeper. During the setup you'll need to specify your KH Keeper's local IP address (best if this is a static IP).

The integration will create a web socket to your KH Keeper using local IP communications (no cloud) and create the following sensors:

- KH Value
- PH Value
- Reagent Remaining\*
- Test Progress
- Test State

\* **Note:** for Reagent Remaining there are some issues where the value is not properly extracted reliably so I've had to hard code some minimum and maximum values (50ml minimum and 2000ml maximum) for the remaining reagent that prevent the sensors updating if the wrong data is read out.

I spent some time trying to decipher the websocket protocol the KH Keeper uses (I'll need to try and publish this somehow/somewhere) but I haven't been able to completely reverse engineer it yet. Any help would be greatly appreciated.

I have been using this integration since May '26 and it has been working well and reliably for me.
