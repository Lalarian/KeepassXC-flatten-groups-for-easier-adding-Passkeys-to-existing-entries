# KeepassXC--flatten-groups-for-easier-adding-Passkeys-to-existing-entries
WARNING: This will DELETE all your existing groups! It will FIRST add a property to each entry in it's advanced tabs, named 'category' and a value with the name of the group the entry is in. Then it will MOVE all entries to the default browser extension's group 'KeePassXC-Browser Passwords' and then it will DELETE all groups.

The information which group an entry was in will be retained inside it's Category property (You can easily change the property's name from Category to what you prefer in the script!). So this will NOT work reliably if you have multiple groups with identical names as sub-groups within different parent-groups.
Created by Manus.im

I also had him make a revert script (regroup) which will read the Category properties from each entry, create groups with the given name, move all entries to their group and delete the property.I now also tried this script, and it's working, too.

Requirements:
python3 and pykeepass which should both be installed from your distribution's repositories.
