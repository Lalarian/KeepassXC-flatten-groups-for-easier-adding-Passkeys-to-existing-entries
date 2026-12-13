# KeepassXC--flatten-groups-for-easier-adding-Passkeys-to-existing-entries
WARNING: This will DELETE all your existing groups! It will FIRST add a property to each entry in it's advanced tabs, named 'category' and a value with the name of the group the entry is in. Then it will MOVE all entries to the default browser extension's group 'KeePassXC-Browser Passwords' and then it will DELETE all groups.

The information which group an entry was in will be retained inside it's Category property. So this will NOT work reliably if you have multiple groups with identical names as sub-groups within different parent-groups.
Created by Manus.im

I also had him make a revert script (regroup) which will read the Category properties from each entry, create groups with the given name, move all entries to their group and delete the property. BUT: I did NOT try the regroup script! (It shouldn't be a problem to fix it if it doesn't work for anyone, using AI, of course!). Feel free to give ma a note if it worked for you, so I can update this text.
